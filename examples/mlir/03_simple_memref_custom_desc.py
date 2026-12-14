import numpy as np

from ctypes import pointer, c_double, byref, c_void_p, POINTER, Structure, c_int64

from mlir.ir import Context, Location, Module, InsertionPoint, F64Type, MemRefType, IndexType
from mlir.dialects import arith, func, memref, scf
from mlir.passmanager import PassManager
from mlir.execution_engine import ExecutionEngine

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

    # 이중 포인터가 필요합니다.
    fn_pp = lambda x: pointer(pointer(x))
    engine.invoke("sum", fn_pp(desc), byref(out))

    # 데이터 확인해봅니다.
    np.testing.assert_allclose(out.value, values.sum())
