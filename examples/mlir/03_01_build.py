from mlir.dialects import func, arith, memref, scf
from mlir.ir import Context, Location, Module, InsertionPoint
from mlir.ir import F64Type, MemRefType, FunctionType, IndexType, UnitAttr
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

with Context(), Location.unknown():
    module = Module.create()

    f64 = F64Type.get()
    dyn = MemRefType.get_dynamic_size()
    mem_t = MemRefType.get([dyn], f64)
    func_t = FunctionType.get([mem_t, mem_t, mem_t], [])

    with InsertionPoint(module.body):
        # 이번엔 @func.FuncOp.from_py_func 이거 안쓰고 만들어봅니다.
        # 개인적으로 return 값을 고성능을 고려한다면 return 값을 받는 것보단 먼저 할당하는 것을 선호합니다.
        # emit_c_interface를 이번엔 이런 방식으로 할당해봅니다.
        func_op = func.FuncOp("CustomSum", func_t)
        func_op.attributes["llvm.emit_c_interface"] = UnitAttr.get()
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
    pm.add("convert-scf-to-cf")
    pm.add("convert-to-llvm")
    pm.add("reconcile-unrealized-casts")
    pm.run(module.operation)

    # obj 파일을 만듭니다.
    engine = ExecutionEngine(module, opt_level=3)
    engine.dump_to_object_file("example.obj")
