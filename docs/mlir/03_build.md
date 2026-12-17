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

우리는 BLAS, LAPACK, EIGEN과 같은 훌륭한 라이브러리보다 빠를 수 없습니다. numpy도 blas와 lapack을 연결한 것이니 이길 수 없는 것은 매 마찬가지입니다. 다만, 해당 연산들은 매우 범용적인 기능을 갖추었기 때문에 매우 특수한 상황에서 MLIR을 써가며 사용할 이유가 존재합니다.

위 코드에서 각 숫자별로 배열을 생성한 이후에 합치고 다시 계산하는 것을 알 수 있습니다. 컴퓨터에서 가장 줄여야하는 것이 할당에 걸리는 시간인데, 위 계산 방식은 할당이 엄청 많게 되는 것을 피할 수 없습니다. 이를 MLIR로 모든 연산을 한번에 빌드할 수 있다면 크나큰 장점이 있습니다. 해당 코드를 GPU로 전환할 수 있다는 점도 매력적인 요소 중 하나 입니다.

## Build Native

이전에 obj 파일을 만드는 법을 소개한 적 있습니다. A + B = C 함수를 개발하면서 한번 더 살펴보겠습니다.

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
    engine.dump_to_object_file("example.obj")
```

example.obj 파일이 완성 되었으며 opt_level이 3이기 때문에 최대한 최적화 됬다고 생각할 수 있습니다. 이 파일을 사용할 수 있는 방법으로 여러가지를 소개하겠습니다.


## clang build

MLIR 설치할 때 자연스럽게 설치한 clang 입니다. 당연히 clang으로 빌드할 수 있습니다.

```bash
# lib 파일만 만들고 싶을 경우
llvm-lib /OUT:example_static.lib example.obj
```

```bash
# lib, dll 둘다 만들고 싶을 경우 (여기서 lib는 dll import를 위합니다.)
clang -shared example.obj -o example.dll "-Wl,/EXPORT:_mlir_ciface_CustomSum"
```

/EXPORT 뒤에 있는 함수명은 우리가 설정한 함수 앞에 `_mlir_ciface_` 이것이 붙습니다. 자동으로 해당 명령어를 실행하기 위해서 함수명은 PassManager 사용하기 전에 다음과 같은 코드로 얻을 수 있습니다.

```python
symbols = [op.name for op in module.body.operations]
```

## msvc build

msvc로 빌드하려면 x64 Native Tools Command Prompt 같은 명령행 실행창을 열어야합니다. 그러고 다음과 같은 명령어로 lib 파일과 dll 파일을 얻을 수 있습니다.

```bash
# lib 파일만 만들고 싶을 경우
lib /OUT:example_static.lib example.obj
```

```bash
# lib, dll 둘다 만들고 싶을 경우 (여기서 lib는 dll import를 위합니다.)
link /DLL /OUT:example.dll /EXPORT:_mlir_ciface_CustomSum example.obj msvcrt.lib
```

## DLL 사용하기

DLL이 생겼으니 Python에서 불러와 사용할 수 있습니다. 배포를 했다고 생각하면 MLIR을 import 해서 쓸 수 없다는 것을 의미합니다. 다음과 같이 해당 함수를 사용할 수 있습니다.




