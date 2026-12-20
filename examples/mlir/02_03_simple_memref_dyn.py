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

            res = arith.ConstantOp(f64, 0.0)

            loop = scf.ForOp(c0, ub, c1, [res.result])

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
    values = np.array([1, 2, 3, 5, 7], dtype=np.float64)
    out = c_double(0)

    # MLIR 규약에 맞게 설정해야합니다.
    desc = get_ranked_memref_descriptor(values)

    # 이중 포인터가 필요합니다.
    fn_pp = lambda x: pointer(pointer(x))
    engine.invoke("sum", fn_pp(desc), byref(out))

    # 데이터 확인해봅니다.
    np.testing.assert_allclose(out.value, values.sum())
