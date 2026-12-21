# Build

MLIR을 jit으로 쓰는건 사실 다른 라이브러리를 사용하는 것이 개인적으로 더 낫다고 생각합니다. 왜냐하면 이미 너무 훌륭한 구현체이기 때문입니다. 엔지니어링 활동을 하면서 MLIR을 개인이 개발할 때의 장점은 작은 연산의 최적화에 있다고 생각합니다.

예를 들어 어떤 최소제곱법을 계산한다고 생각해봅시다. Feature를 만들게 될텐데, 가장 쉬운 Feature 중 하나가 Polynomial Feature 입니다. 간단하게 2-degree를 계산한다고 하면 다음과 같은 numpy 코드를 작성하게 됩니다.

```python
import numpy as np

N = 100

x0 = np.random.random(N)
x1 = np.random.random(N)
y = np.random.random(N)

stack = [np.ones_like(x0), x0, x1, x0**2, x0 * x1, x1**2]
X = np.column_stack(stack)
coef, *_ = np.linalg.lstsq(X, y)

pred = X @ coef
```

우리는 BLAS, LAPACK, EIGEN과 같은 훌륭한 라이브러리보다 빠를 수 없습니다. numpy도 blas와 lapack을 연결한 것이니 이길 수 없는 것은 매한가지입니다. 다만, 해당 연산들은 매우 범용적인 기능을 갖추었기 때문에 매우 특수한 상황에서 MLIR을 써가며 사용할 이유가 존재합니다.

위 코드에서 각 숫자별로 배열을 생성한 이후에 합치고 다시 계산하는 것을 알 수 있습니다. 컴퓨터에서 줄여야 하는 비용 중 하나가 할당 시간인데, 위 계산 방식은 할당이 엄청 많게 되는 것을 피할 수 없습니다. 이를 MLIR로 모든 연산을 한번에 빌드할 수 있다면 크나큰 장점이 있습니다. 해당 코드를 GPU로 전환할 수 있다는 점도 매력적인 요소 중 하나 입니다.

## Build Native

이전에 obj 파일을 만드는 법을 소개한 적 있습니다. 코드를 이해하기 위한 가장 쉬운 함수인 A + B = C 를 개발하면서 한번 더 살펴보겠습니다.

```bash
uv run examples/mlir/03_01_build.py
```

```python
from mlir.dialects import func, arith, memref, scf
from mlir.ir import Context, Location, Module, InsertionPoint
from mlir.ir import F64Type, MemRefType, FunctionType, IndexType
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    module = Module.create()

    f64 = F64Type.get()
    dyn = MemRefType.get_dynamic_size()
    mem_t = MemRefType.get([dyn], f64)

    # 이번엔 @func.FuncOp.from_py_func 이거 안쓰고 만들어봅니다.
    # 개인적으로 return 값을 고성능을 고려한다면 return 값을 받는 것보단 먼저 할당하는 것을 선호합니다.
    func_t = FunctionType.get([mem_t, mem_t, mem_t], [])

    with InsertionPoint(module.body):
        func_op = func.FuncOp("CustomSum", func_t)
        entry = func_op.add_entry_block()

        with InsertionPoint(entry):
            a, b, c = entry.arguments

            c0 = arith.ConstantOp(IndexType.get(), 0)
            c1 = arith.ConstantOp(IndexType.get(), 1)
            ub = memref.dim(a, c0.result)

            for_op = scf.ForOp(c0, ub, c1)

            with InsertionPoint(for_op.body):
                i = for_op.induction_variable

                a0 = memref.LoadOp(a, [i]).result
                b0 = memref.LoadOp(b, [i]).result
                val = arith.AddFOp(a0, b0).result

                memref.StoreOp(val, c, [i])

                scf.YieldOp([])

            func.ReturnOp([])

    pm = PassManager("builtin.module")
    pm.add("func.func(llvm-request-c-wrappers)")
    pm.add("convert-scf-to-cf")
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    # obj 파일을 만듭니다.
    engine = ExecutionEngine(module, opt_level=3)
    engine.dump_to_object_file("my_library.obj")
```

my_library.obj 파일이 완성 되었으며 opt_level이 3이기 때문에 최대한 최적화됐다고 생각할 수 있습니다. 이 파일을 사용할 수 있는 방법으로 여러가지를 소개하겠습니다.


## clang build

MLIR 설치할 때 자연스럽게 설치한 clang 입니다. 당연히 clang으로 빌드할 수 있습니다.

```bash
# lib 파일만 만들고 싶을 경우
llvm-lib /OUT:my_library_static.lib my_library.obj
```

```bash
# lib, dll 둘다 만들고 싶을 경우 (여기서 lib는 dll import를 위합니다.)
clang -shared my_library.obj -o my_library.dll "-Wl,/EXPORT:_mlir_ciface_CustomSum"
```

/EXPORT 뒤에 있는 함수명은 우리가 설정한 함수 앞에 `_mlir_ciface_` 이것이 붙습니다. 자동으로 해당 명령어를 실행하기 위해서 함수명은 PassManager 사용하기 전에 다음과 같은 코드로 얻을 수 있습니다.

```python
symbols = [op.name for op in module.body.operations]
```

## msvc build

msvc로 빌드하려면 x64 Native Tools Command Prompt 같은 명령행 실행창을 열어야합니다. 그러고 다음과 같은 명령어로 lib 파일과 dll 파일을 얻을 수 있습니다.

```bash
# lib 파일만 만들고 싶을 경우
lib /OUT:my_library_static.lib my_library.obj
```

```bash
# lib, dll 둘다 만들고 싶을 경우 (여기서 lib는 dll import를 위합니다.)
link /DLL /OUT:my_library.dll /EXPORT:_mlir_ciface_CustomSum my_library.obj msvcrt.lib
```

## DLL 사용하기

DLL이 생겼으니 Python에서 불러와 사용할 수 있습니다. 배포 환경에서는 MLIR을 import할 수 없다는 뜻입니다. 다음과 같이 해당 함수를 사용할 수 있습니다.

```bash
uv run examples/mlir/03_02_use_dll.py
```
```python
import numpy as np
from ctypes import Structure, c_void_p, POINTER, c_int64, CDLL, byref


# 기존에 번거롭다고 했던 구조체를 구현해야합니다. 이와 같이 구현할수 있습니다.
def build_memref_type(value_type: type, rank: int):
    class MemRef(Structure):
        _fields_ = [
            ("allocated", c_void_p),
            ("aligned", POINTER(value_type)),
            ("offset", c_int64),
            ("sizes", c_int64 * rank),
            ("strides", c_int64 * rank),
        ]

    return MemRef


# 다음과 같은 보조 함수를 통해 처리하면 됩니다.
def to_memref(arr: np.ndarray):
    value_type = np.ctypeslib.as_ctypes_type(arr.dtype)
    return build_memref_type(value_type, arr.ndim)(
        arr.ctypes.data,
        arr.ctypes.data_as(POINTER(value_type)),
        0,
        (c_int64 * arr.ndim)(*arr.shape),
        (c_int64 * arr.ndim)(*(s // arr.itemsize for s in arr.strides)),
    )


module = CDLL("./my_library.dll")

N = 999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)

a_desc = to_memref(a)
b_desc = to_memref(b)
c_desc = to_memref(c)

# _mlir_ciface_ 로 시작되는 함수를 사용합니다.
func = module._mlir_ciface_CustomSum
func.argtypes = [POINTER(type(a_desc)), POINTER(type(b_desc)), POINTER(type(c_desc))]
func.restype = None

func(byref(a_desc), byref(b_desc), byref(c_desc))

np.testing.assert_allclose(a + b, c)
```

위 함수를 가지고 간단한 벤치마크를 진행하는 코드를 작성하면 다음과 같습니다.

```python
from timeit import default_timer as timer

N = 999999  # 이 숫자를 바꿔가며 벤치마크를 진행합니다.
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)
e = np.empty_like(a)

# 실제로 할당하는 순간부터 numpy와 다르므로 여기서부터 시간을 확인합니다.
t0 = timer()
a_desc = to_memref(a)
b_desc = to_memref(b)
c_desc = to_memref(c)
func = module._mlir_ciface_CustomSum
func.argtypes = [POINTER(type(a_desc)), POINTER(type(b_desc)), POINTER(type(c_desc))]
func.restype = None
func(byref(a_desc), byref(b_desc), byref(c_desc))
t1 = timer()

# numpy 시간을 측정합니다. numpy도 미리 할당한 변수를 사용합니다.
t2 = timer()
np.add(a, b, out=e)
t3 = timer()

np.testing.assert_allclose(c, e)
print(f"MLIR : {t1 - t0}, numpy : {t3 - t2}")
```

개인 pc에 따라 다르겠지만 제 PC에서의 경우 N = 999999 이상은 되어야 numpy보다 더 나은 성능을 얻을 수 있었습니다. 작은 데이터는 오히려 더 손해입니다. python에서의 Structure의 성능이 극악하다고 알려져 있습니다. 그렇다면 이것을 우회할 방법이 크게 2가지 정도 제안할 수 있습니다.


## cython build

cython으로 빌드하면 lib나 dll을 만들지 않아도 되면서 dll대신 pyd 파일을 배포하면 된다는 장점이 있습니다. 환경설정이 다소 복잡하나, 이 글에는 이미 msvc는 설치되어있다는 점을 가정하고 있으며 pyproject.toml로 빌드하지 않아도 cython이 있다면 그냥 명령어로 빌드할 수 있습니다.

```bash
# 보통 cython이 배포용은 아니니까 dev로 설치합니다.
uv add --dev setuptools cython
```

이미 my_library.obj 파일이 존재하기 때문에 setup.py 파일을 다음과 같이 작성합니다.

```python
from setuptools import setup, Extension
from Cython.Build import cythonize

extension = [
    Extension(
        "my_library",
        sources=["my_library.pyx"],
        include_dirs=["."],
        library_dirs=["."],
        extra_objects=["my_library.obj"],
        extra_compile_args=["/O2"],
    ),
]

setup(ext_modules=cythonize(extension))
```

위 코드에서 볼 수 있듯 pyx 파일이 필요합니다. pyx 파일은 cython 개발할 때 쓰는 확장자로 cython 자체도 꽤 큰 학습의 주제이므로 여기서는 설명하지 않고 MLIR을 위한 인터페이스만 작성해보겠습니다.

MLIR은 C ABI를 제공하고 있기 때문에 C ABI를 위해선 header 파일이 필요합니다. 다만 한줄짜리이므로 pyx 파일에 간단하게 작성할 수 있습니다.

```python
# cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport cython

from libc.stdint cimport int64_t

# 한줄 짜리 헤더파일 만들기 번거로우니 직접 만듭니다.
cdef extern from *:
    void _mlir_ciface_CustomSum(void*, void*, void*);

# Python에서 구현한 것처럼 sizes, strides를 자동으로 만들긴 어렵습니다.
ctypedef struct Memref1D:
    void* allocated
    double* aligned
    int64_t offset
    int64_t sizes[1]
    int64_t strides[1]

# 그래도 편의 함수는 만들 수 있습니다.
cdef void fill_memref_1d(double[::1] values, Memref1D* desc):
    desc.allocated = &values[0]
    desc.aligned = &values[0]
    desc.offset = 0
    desc.sizes[0] = values.shape[0]
    desc.strides[0] = 1

def custom_sum(double[::1] a, double[::1] b, double[::1] out):

    cdef:
        Memref1D a_desc
        Memref1D b_desc
        Memref1D out_desc

    fill_memref_1d(a, &a_desc)
    fill_memref_1d(b, &b_desc)
    fill_memref_1d(out, &out_desc)

    _mlir_ciface_CustomSum(&a_desc, &b_desc, &out_desc)
```

위 코드를 다음과 같은 명령어로 빌드할 수 있습니다.

```bash
uv run setup.py build_ext --inplace
```

사용하는 코드는 다음과 같습니다.

```python
import numpy as np

from my_library import custom_sum

N = 99999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)

custom_sum(a, b, c)

np.testing.assert_allclose(a + b, c)
```

구현은 다소 귀찮았지만, 사용은 쉽게할 수 있습니다. 위에 언급을 이미 했지만 배열을 자동으로 설정할 수는 없습니다. 만약 (N, M) 같은 M 차원의 경우 일일히 구현이 필요하다는 큰 불합리함이 있습니다. 다음과 같은 벤치마크 코드를 작성할 수 있습니다.

```python
import numpy as np

from timeit import default_timer as timer
from my_library import custom_sum

N = 999999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)
e = np.empty_like(a)

t0 = timer()
custom_sum(a, b, c)
t1 = timer()

t2 = timer()
np.add(a, b, out=e)
t3 = timer()

np.testing.assert_allclose(c, e)
print(t1 - t0, t3 - t2)
```

간단하게 시간 체크 했을 때 N이 99 미만일 때도 numpy 보다 더 나은 성능을 보여주는 것을 알 수 있었습니다. 어차피 제가 짠 코드가 있으니 따로 개발하지 않고 약간 변형하여 사용한다면 큰 번거로움 없이 고성능의 커널을 사용할 수 있습니다.

## pybind11 build

cython으로 빌드했을 때 언급했듯, Memref의 타입을 결정을 해놓고 구현을 해야한다는 단점을 pybind11을 사용하면 제거할 수 있습니다. 게다가 똑같이 pyd 파일을 만들 수 있습니다. 그러나 pybind11의 가장 큰 단점은 환경설정을 하는 것입니다.

어차피 MLIR을 위해서 전역에 numpy와 nanobind를 설치해두었으니 pybind11도 전역으로 설치해둡니다.

```bash
python -m pip install pybind11
```

cmake 프로젝트를 만듭니다.

```cmake
cmake_minimum_required (VERSION 4.3)

project ("my_library")

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# 파이썬 경로 설정이 필요합니다. Python_ROOT_DIR로 설정하면 됩니다.
set(Python_ROOT_DIR "C:/dev/Python315")

# MLIR 빌드한 위치는 이미 알고 있습니다. (MLIR_ROOT_DIR 이건 임의의 변수입니다.)
set(MLIR_ROOT_DIR "C:/dev/llvm-project/install")

# pybind11을 설치했다면 다음과 같이 등록하면 find_package에서 찾아줍니다.
list(APPEND CMAKE_PREFIX_PATH "${Python_ROOT_DIR}/Lib/site-packages/pybind11")
find_package(pybind11 CONFIG REQUIRED)
find_package(Python REQUIRED COMPONENTS Interpreter Development.Embed)

# pyd 파일을 빌드해줄 주체입니다. obj를 포함합니다.
pybind11_add_module(my_library main.cpp my_library.obj)

# MLIR include 경로를 등록합니다.
target_include_directories(my_library PRIVATE "${MLIR_ROOT_DIR}/include")

# 라이브러리를 등록합니다.
# MLIR에서 우리가 필요한 건 mlir_c_runner_utils.lib 입니다.
target_link_libraries(
	my_library PRIVATE 
	pybind11::embed
	"${MLIR_ROOT_DIR}/lib/mlir_c_runner_utils.lib"
)

# 파이썬 프로젝트와 기본적으로 다른 위치에서 개발할 가능성이 높기 때문에
# 빌드된 pyd 파일을 이동할 필요가 있습니다. 편의상 ROOT의 pyd 폴더로 이동시켰습니다.
add_custom_command(TARGET my_library POST_BUILD
	COMMAND ${CMAKE_COMMAND} -E make_directory "${CMAKE_SOURCE_DIR}/pyd"
    COMMAND ${CMAKE_COMMAND} -E copy_if_different $<TARGET_FILE:my_library> "${CMAKE_SOURCE_DIR}/pyd"
	COMMENT "Depolying PYD -> ${CMAKE_SOURCE_DIR}/pyd"
)
```

실제 구현하는 코드는 다음과 같습니다.

```cpp
#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>

#include <mlir/ExecutionEngine/CRunnerUtils.h>

// 상대적으로 차원을 쉽게 설정할 수 있으며 C ABI를 고려해야합니다.
using Memref1D = StridedMemRefType<double, 1>;
extern "C" void _mlir_ciface_CustomSum(Memref1D*, Memref1D*, Memref1D*);

// c_style의 배열이 가급적 적용되길 바라므로 ArrayType을 설정합니다.
namespace py = pybind11;
using ArrayType = py::array_t<double, py::array::c_style>;

// memref_1d를 설정할 헬퍼함수를 만듭니다.
void fill_memref_1d(const ArrayType& arr, Memref1D* memref) {

	auto info = arr.request();

	memref->basePtr = static_cast<double*>(info.ptr);
	memref->data = static_cast<double*>(info.ptr);
	memref->offset = 0;
	memref->sizes[0] = info.shape[0];
	memref->strides[0] = info.strides[0] / sizeof(double);
}

// 적용합니다.
PYBIND11_MODULE(my_library, m) {
	m.def("custom_sum", [](const ArrayType& a, const ArrayType& b, ArrayType& out) {

		StridedMemRefType<double, 1> a_desc;
		StridedMemRefType<double, 1> b_desc;
		StridedMemRefType<double, 1> out_desc;

		fill_memref_1d(a, &a_desc);
		fill_memref_1d(b, &b_desc);
		fill_memref_1d(out, &out_desc);

		_mlir_ciface_CustomSum(&a_desc, &b_desc, &out_desc);

		});
}
```

위 코드를 사용하는 방법은 다음과 같습니다.

```python
import numpy as np
from my_library import custom_sum

N = 999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)

custom_sum(a, b, c)
np.testing.assert_allclose(a + b, c)
```

단순 numpy 계산과 비교해본다면, 환경에 따라 다르겠지만 N 이 적을 때는 유의미한 속도 차이를 볼 수 없으며 커질수록 MLIR로 구현한 구현체가 더 성능이 좋은 것을 확인할 수 있습니다. 다만, cython 대비 엄청나게 큰 효과가 있긴 어렵다고 생각은 하는데, 몇가지 편의사항을 고려하면 구현할만은 하다고 생각합니다.

