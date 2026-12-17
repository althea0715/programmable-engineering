# %%

import numpy as np
from ctypes import Structure, c_void_p, POINTER, c_int64, CDLL, byref


# 기존에 번거롭다고 했던 구조체를 구현해야합니다.
def build_memref_type(value_type, rank: int):
    class MemRef(Structure):
        _fields_ = [
            ("allocated", c_void_p),
            ("aligned", POINTER(value_type)),
            ("offset", c_int64),
            ("sizes", c_int64 * rank),
            ("strides", c_int64 * rank),
        ]

    return MemRef


def to_memref(arr: np.ndarray):
    value_type = np.ctypeslib.as_ctypes_type(arr.dtype)
    return build_memref_type(value_type, arr.ndim)(
        arr.ctypes.data,
        arr.ctypes.data_as(POINTER(value_type)),
        0,
        (c_int64 * arr.ndim)(*arr.shape),
        (c_int64 * arr.ndim)(*(s // arr.itemsize for s in arr.strides)),
    )


module = CDLL("./example.dll")

a = np.array([1, 2, 3], dtype=np.float64)
b = np.array([2, 7, 4], dtype=np.float64)
c = np.empty_like(a)

a_desc = to_memref(a)
b_desc = to_memref(b)
c_desc = to_memref(c)

func = module._mlir_ciface_CustomSum
func.argtypes = [POINTER(type(a_desc)), POINTER(type(b_desc)), POINTER(type(c_desc))]
func.restype = None

func(byref(a_desc), byref(b_desc), byref(c_desc))
