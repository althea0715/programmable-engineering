# Hello MLIR


## MLIR Native

mlir을 가장 간단하게 작성해보겠습니다.

```mlir
// example.mlir
module {
    // 그냥 아무것도 안하고 123을 리턴하는 main 함수입니다.
    func.func @main() -> i32{
        %0 = arith.constant 123 : i32
        func.return %0 : i32
    }
}
```

`mlir-opt.exe` 를 통해 직접 작성한 mlir 파일을 최적화 할 수 있습니다. 이를 위한 수 많은 옵션이 있지만 지금은 func와 arith를 쓰고 있기 때문에 다음과 같은 옵션과 함께 수행해줘야합니다.

```bash
mlir-opt example.mlir --convert-to-llvm --reconcile-unrealized-casts -o example_opt.mlir
```

`convert-to-llvm`을 통해 자동으로 llvm에서 쓸 수 있는 형태로 lowering을 수행하며, `reconcile-unrealized-casts`를 통해 불필요한 연산을 제외합니다. 이렇게 되면 `example_opt.mlir`를 얻을 수 있으며, 아직 사용할 수는 없습니다. LLVMIR로 변경이 필요합니다.

```bash
mlir-translate --mlir-to-llvmir example_opt.mlir -o example_opt.ll
```

변경되었으면 빌드할 수 있습니다. (main 함수가 없으면 exe로 빌드가 되지 않습니다.)

```bash
clang -O3 example_opt.ll -o example_opt.exe
```

윈도우에서는 return code를 확인할 수 없으니, 아래와 같이 실행하고 확인해봅니다. 123 값을 확인할 수 있습니다. 

```bash
example_opt.exe
echo %ERRORLEVEL%
```

**int main()** 함수가 있기 때문에 exe 파일을 만들 수 있습니다. 다만 exe파일로 도출되는 것 자체는 신기하지만 실제 사용에는 불편합니다.

## MLIR with Python

VSCODE에는 MLIR을 위한 확장이 있어서 Syntax highlighting이 되어 그래도 편리하게 코드를 작성할 수 있습니다. 하지만, 자동완성이 되진 않습니다. 또한 일일히 빌드를 진행해야하는 단점이 있습니다. 어차피 MLIR을 Python으로 작성하더라도 obj 파일을 만들거나 lib 파일을 만들어 사용하는 형태를 띄므로 편리하게 개발하는게 좋습니다. 위의 코드를 Python으로 전환해보겠습니다.

```bash
uv run examples/mlir/01_simple_mlir.py
```

```python
from ctypes import c_int32, byref
from mlir.ir import Context, Location, Module, InsertionPoint, IntegerType
from mlir.dialects import arith, func
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    module = Module.create()
    i32 = IntegerType.get_signless(32)

    with InsertionPoint(module.body):

        @func.FuncOp.from_py_func()
        def main():
            a = arith.ConstantOp(i32, 123)
            return a

    # Pass 적용 전 MLIR 코드 보는 방법
    print(module)

    # LLVM Dialect로 변환하기 위한 Pass Pipeline을 구성합니다.
    pm = PassManager("builtin.module")

    # ExecutionEngine.invoke()를 통해 함수를 호출할 수 있도록
    # 각 func.func에 llvm.emit_c_interface 속성을 부여합니다.
    # C Interface Wrapper는 LLVM 변환 과정에서 생성됩니다.
    pm.add("func.func(llvm-request-c-wrappers)")
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    # Pass 적용 후 MLIR 코드 보는 방법
    print(module)

    # 실행을 합니다.
    engine = ExecutionEngine(module, opt_level=3)
    result = c_int32()
    engine.invoke("main", byref(result))

    # 필요에 따라 obj 파일을 생성할 수 있습니다.
    # engine.dump_to_object_file("example.obj")

    print(result.value)
```

위 코드는 main 함수를 exe 파일로 만들어서 출력했던 것과 다르게 main이라는 함수 자체를 Python에서 부른 형태입니다. JIT Compilation을 사용한 형태입니다.

## JIT Compilation

JIT 방식으로 개발하고 정상적으로 동작하면 obj 파일로 전환하여 빌드하는 형태를 취하는 것이 개인적으로 합리적이라 생각합니다. 즉, 완성 직전까지 JIT 방식 사용해야한다는 말입니다. main 함수를 만들었던 예시와 다르게 실제 데이터를 넣고 수행하는 add 함수를 작성해보겠습니다. 


```python
from ctypes import c_double, byref
from mlir.ir import Context, Location, Module, InsertionPoint, F64Type, UnitAttr
from mlir.dialects import arith, func
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    module = Module.create()
    f64 = F64Type.get()

    with InsertionPoint(module.body):

        @func.FuncOp.from_py_func(f64, f64)
        def mlir_add(lhs, rhs):
            return arith.addf(lhs, rhs)

    # mlir_add 함수만 c 언어 인터페이스를 지원합니다.
    mlir_add.func_op.attributes["llvm.emit_c_interface"] = UnitAttr.get()

    # LLVM Dialect로 변환하기 위한 Pass Pipeline을 구성합니다.
    pm = PassManager("builtin.module")
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    # 임의의 변수를 만들고 실행 합니다.
    engine = ExecutionEngine(module, opt_level=3)
    lhs = c_double(2)
    rhs = c_double(3)
    res = c_double(0)

    # 리턴 값은 자동으로 마지막 변수에 등록됩니다.
    engine.invoke("mlir_add", byref(lhs), byref(rhs), byref(res))

    print(res.value)
```

pm.run 이후에 module을 print 하면 다음과 같은 mlir 파일을 얻을 수 있습니다.

```mlir
module {
  llvm.func @mlir_add(%arg0: f64, %arg1: f64) -> f64 attributes {llvm.emit_c_interface} {
    %0 = llvm.fadd %arg0, %arg1 : f64
    llvm.return %0 : f64
  }
  llvm.func @_mlir_ciface_mlir_add(%arg0: f64, %arg1: f64) -> f64 attributes {llvm.emit_c_interface} {
    %0 = llvm.call @mlir_add(%arg0, %arg1) : (f64, f64) -> f64
    llvm.return %0 : f64
  }
}
```

`llvm.emit_c_interface` 명령어로 인해 c interface가 생긴 것을 알 수 있습니다. MLIR은 C ABI를 따르므로 그냥 쓰면 되긴 하는데 단순 변수의 경우 굳이 변경하지 않아도 쓸 수 있습니다. 다음과 같이 코드를 변경해서 수행해보세요. invoke 함수 부분만 변경이 있습니다.

```python
from ctypes import c_double, CFUNCTYPE, c_void_p, cast, byref, POINTER
from mlir.ir import Context, Location, Module, InsertionPoint, F64Type
from mlir.dialects import arith, func
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    module = Module.create()
    f64 = F64Type.get()

    with InsertionPoint(module.body):
        @func.FuncOp.from_py_func(f64, f64)
        def mlir_add(lhs, rhs):
            return arith.addf(lhs, rhs)

    # LLVM Dialect로 변환하기 위한 Pass Pipeline을 구성합니다.
    pm = PassManager("builtin.module")
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    # 임의의 변수를 만들고 실행 합니다.
    engine = ExecutionEngine(module, opt_level=3)
    lhs = c_double(2)
    rhs = c_double(3)
    res = c_double(0)

    # 함수의 주소를 얻습니다.
    fn_addr = engine.raw_lookup("mlir_add")

    # 함수를 설정합니다. 기본적으로 return이 없으며 void**로 변수를 받습니다.
    fn = CFUNCTYPE(None, POINTER(c_void_p))(fn_addr)

    # void**에 맞게 arguments를 변형합니다.
    args = (c_void_p * 3)(cast(byref(lhs), c_void_p), cast(byref(rhs), c_void_p), cast(byref(res), c_void_p))

    # 함수를 수행합니다.
    fn(args)

    print(res.value)
```

raw_lookup 대신 lookup 함수가 있긴한데, 이는 CFUNCTYPE 까지 자동으로 써주는 함수일 뿐 `llvm.emit_c_interface` 명령어가 필요합니다. 가급적 편의를 위해 `llvm.emit_c_interface` 명령어를 사용하는 것이 좋습니다. 

```mlir
module {
  llvm.func @mlir_add(%arg0: f64, %arg1: f64) -> f64 {
    %0 = llvm.fadd %arg0, %arg1 : f64
    llvm.return %0 : f64
  }
}
```

내부 구성상 packed wrapper는 void** 하나를 받고, 배열에는 인자와 결과 각각의 포인터를 담기 때문에 번거롭지만 3개의 void 포인터로 전환하였습니다.


