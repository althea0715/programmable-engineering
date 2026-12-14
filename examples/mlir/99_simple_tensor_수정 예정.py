import numpy as np

from ctypes import pointer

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

        @func.FuncOp.from_py_func(memref_t, memref_t, memref_t)
        def addv(lhs, rhs, out):

            lb = arith.ConstantOp(IndexType.get(), 0)
            ub = arith.ConstantOp(IndexType.get(), 3)
            step = arith.ConstantOp(IndexType.get(), 1)

            loop = scf.ForOp(lb, ub, step)

            with InsertionPoint(loop.body):
                i = loop.induction_variable

                a = memref.LoadOp(lhs, [i]).result
                b = memref.LoadOp(rhs, [i]).result
                v = arith.AddFOp(a, b).result

                memref.StoreOp(v, out, [i])

                # scf.loop 끝을 알리기 위해 반드시 필요합니다.
                scf.YieldOp([])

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
    a = np.array([1, 2, 3], dtype=np.float64)
    b = np.array([4, 6, 7], dtype=np.float64)
    c = np.empty(3, dtype=np.float64)

    # MLIR 규약에 맞게 설정해야합니다.
    a_desc = get_ranked_memref_descriptor(a)
    b_desc = get_ranked_memref_descriptor(b)
    c_desc = get_ranked_memref_descriptor(c)

    # 이중 포인터가 필요합니다.
    fn_pp = lambda x: pointer(pointer(x))
    engine.invoke("addv", fn_pp(a_desc), fn_pp(b_desc), fn_pp(c_desc))

    print(c)
