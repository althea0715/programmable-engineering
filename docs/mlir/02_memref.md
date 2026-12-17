# MemRefType

MLIR을 쓸 때 실수나 정수 한개의 숫자를 계산하는 것을 바라고 있지 않습니다. 배열을 처리하는 방법을 기록합니다.

## Reduction (Sum)

아래와 같은 연산은 항상 수행하게 됩니다.

```python
import numpy as np

values = np.array([1, 2, 3])
out = np.sum(values)
```

위와 같은 연산을 설계해봅시다.

```bash
uv run examples/mlir/02_01_simple_memref.py
```

```python
import numpy as np

from ctypes import pointer, c_double, byref

from mlir.ir import Context, Location, Module, InsertionPoint, F64Type, MemRefType, IndexType
from mlir.dialects import arith, func, memref, scf
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine
from mlir.runtime import get_ranked_memref_descriptor

with Context(), Location.unknown():
    module = Module.create()
    f64 = F64Type.get()

    memref_t = MemRefType.get([3], f64)

    with InsertionPoint(module.body):

        @func.FuncOp.from_py_func(memref_t)
        def sum(values):

            lb = arith.ConstantOp(IndexType.get(), 0)
            ub = arith.ConstantOp(IndexType.get(), 3)
            step = arith.ConstantOp(IndexType.get(), 1)

            res = arith.ConstantOp(f64, 0.0)

            loop = scf.ForOp(lb, ub, step, [res.result])

            with InsertionPoint(loop.body):
                i = loop.induction_variable
                acc = loop.inner_iter_args[0]

                value = memref.LoadOp(values, [i]).result
                value = arith.AddFOp(acc, value).result

                scf.YieldOp([value])

            return loop.results[0]

    # LLVM Dialect로 변환하기 위한 Pass Pipeline을 구성합니다.
    pm = PassManager("builtin.module")
    pm.add("func.func(llvm-request-c-wrappers)")
    pm.add("convert-scf-to-cf")  # scf를 쓰기 때문에 해당 Pass가 필요합니다.
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    print(f"Verify : {module.operation.verify()}")

    # 임의의 변수를 만들고 실행 합니다.
    engine = ExecutionEngine(module, opt_level=3)

    # Python에서 변수 할당하여 메모리에 직접 기입할 준비를 합니다.
    values = np.array([1, 2, 3], dtype=np.float64)
    out = c_double(0)

    # MLIR 규약에 맞게 설정해야합니다.
    desc = get_ranked_memref_descriptor(values)

    # memref에는 이중 포인터가 필요합니다.
    engine.invoke("sum", pointer(pointer(desc)), byref(out))

    # 데이터 확인해봅니다.
    np.testing.assert_allclose(out.value, values.sum())
```

PassManager를 수행 이전의 MLIR은 다음과 같습니다.

```mlir
module {
  func.func @sum(%arg0: memref<3xf64>) -> f64 {
    %c0 = arith.constant 0 : index
    %c3 = arith.constant 3 : index
    %c1 = arith.constant 1 : index
    %cst = arith.constant 0.000000e+00 : f64

    %0 = scf.for %arg1 = %c0 to %c3 step %c1 iter_args(%arg2 = %cst) -> (f64) {
      %1 = memref.load %arg0[%arg1] : memref<3xf64>
      %2 = arith.addf %arg2, %1 : f64
      scf.yield %2 : f64
    }
    return %0 : f64
  }
}
```

PassManager를 수행 이후의 MLIR은 다음과 같습니다. 단, 너무 길어서 함수명과 파라미터만 발췌하였습니다.

```mlir
module {
  llvm.func @sum(%arg0: !llvm.ptr, %arg1: !llvm.ptr, %arg2: i64, %arg3: i64, %arg4: i64) -> f64 attributes {llvm.emit_c_interface} {
  }
}
```

PassManager 이전에 함수의 파라미터가 %arg0만 있었는데 PassManager 이후에는 5개로 늘었습니다. 

$$
N_{\mathrm{args}}=
\underbrace{2}_{\text{Pointers}}
+\underbrace{1}_{\text{Offset}}
+\underbrace{n}_{\text{Sizes}}
+\underbrace{n}_{\text{Strides}}
=3+2n
$$


<center>

| MemRef| LLVM 파라미터 개수|
|:---:|:---:|
| memref<f64>	| 3|
|memref<3xf64> | 5|
|memref<3x3xf64> |7 |
|memref<3x3x3xf64> |9 |

Table 예시

</center>

memref는 다음과 같은 변수로 구성되어있습니다.

```python
class MemRefDescriptor(Structure):
    _fields_ = [
        ("allocated", c_longlong),  # 원본 메모리 할당 주소
        ("aligned", POINTER(dtype)),  # 실제 인덱싱의 기준 주소
        ("offset", c_longlong),  # 기준 주소로부터의 원소 단위 오프셋
        ("shape", c_longlong * rank),  # 각 차원의 크기
        ("strides", c_longlong * rank),  # 각 차원의 원소 단위 이동 간격
    ]
```

함수 get_ranked_memref_descriptor 는 해당 구조체를 자동으로 만들어주는 역할입니다. 직접 적용하려면 다음과 같은 번거로운 작업들이 수행되어야 합니다.

```bash
uv run examples/mlir/02_02_simple_memref_custom_desc.py
```

```python
import numpy as np

from ctypes import pointer, c_double, byref, c_void_p, POINTER, Structure, c_int64

from mlir.ir import Context, Location, Module, InsertionPoint, F64Type, MemRefType, IndexType
from mlir.dialects import arith, func, memref, scf
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    # 중략...

    # 임의의 변수를 만들고 실행 합니다.
    engine = ExecutionEngine(module, opt_level=3)

    # Python에서 변수 할당하여 메모리에 직접 기입할 준비를 합니다.
    values = np.array([1, 2, 3], dtype=np.float64)
    out = c_double(0)

    class MemRefStructure(Structure):
        _fields_ = [
            ("allocated", c_void_p),
            ("aligned", POINTER(c_double)),
            ("offset", c_int64),
            ("sizes", c_int64 * 1),  # 포인터 연산 대응됩니다. (현재 1차원이라 1이 곱해집니다.)
            ("strides", c_int64 * 1),  # 포인터 연산 대응됩니다. (현재 1차원이라 1이 곱해집니다.)
        ]

    values = np.ascontiguousarray(values)  # 연속 배열이 보장되어야 합니다.

    desc = MemRefStructure()
    desc.allocated = values.ctypes.data
    desc.aligned = values.ctypes.data_as(POINTER(c_double))
    desc.offset = 0  # 데이터를 처음부터 쓰기 때문에 항상 0입니다.
    desc.sizes[:] = values.shape
    desc.strides[:] = (1,)  # 다차원의 경우 : tuple(stride // arr.itemsize for stride in arr.strides)

    # Calling Convention 때문에 이중 포인터가 필요합니다.
    fn_pp = lambda x: pointer(pointer(x))
    engine.invoke("sum", fn_pp(desc), byref(out))

    # 데이터 확인해봅니다.
    np.testing.assert_allclose(out.value, values.sum())
```

get_ranked_memref_descriptor를 쓰는건 당연한 상황이며, 또한 Python을 쓰기 때문에 for문을 조금 간략하게 적용할 수 있습니다.

```python
@func.FuncOp.from_py_func(memref_t)
def sum(values):
    res = arith.ConstantOp(f64, 0.0).result

    for i, acc, result in scf.for_(0, 3, 1, iter_args=[res]):
        value = memref.LoadOp(values, [i]).result
        value = arith.AddFOp(acc, value).result

        scf.YieldOp([value])

    return result
```

이때 iter_args에 따라 acc 부분이 tuple로 받을 수도 있다는 점과 타입추론이 잘 된다는 단점이 있습니다. 또한 result return이 for문에 있는 변수를 끌고 온다는 점이 깔끔하진 않습니다. 다만 귀찮은 변수들 몇개를 처리할 수 있어서 좋긴 합니다.

## Dynamic Shape

지금은 입력하는 갯수가 정해져있었습니다. 당연히 우리는 몇개를 입력받아야 하는지 모르는 상황이 비일비재합니다. 그러므로 다이나믹 처리가 필요합니다. 어렵지는 않습니다.

```python
# 중략

with Context(), Location.unknown():
    # 중략

    # 다이나믹으로 전환합니다.
    dyn_t = MemRefType.get_dynamic_size()
    memref_t = MemRefType.get([dyn_t], f64)

    with InsertionPoint(module.body):

        @func.FuncOp.from_py_func(memref_t)
        def sum(values):

            # 편의상 상수를 미리 만들어둡니다.
            # memref.dim을 구할 때 사용하는 변수는 상수로 입력이 필요합니다.
            c0 = arith.ConstantOp(IndexType.get(), 0)
            c1 = arith.ConstantOp(IndexType.get(), 1)
            ub = memref.dim(values, c0.result)

            # 중략
```