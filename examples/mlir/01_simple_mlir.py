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