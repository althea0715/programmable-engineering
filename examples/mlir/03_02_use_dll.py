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


module = CDLL("./example.dll")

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

# %%

from timeit import default_timer as timer

N = 999999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)
e = np.empty_like(a)

func.restype = None
t0 = timer()

a_desc = to_memref(a)
b_desc = to_memref(b)
c_desc = to_memref(c)

# _mlir_ciface_ 로 시작되는 함수를 사용합니다.
func = module._mlir_ciface_CustomSum
func.argtypes = [POINTER(type(a_desc)), POINTER(type(b_desc)), POINTER(type(c_desc))]


func(byref(a_desc), byref(b_desc), byref(c_desc))
t1 = timer()

t2 = timer()
e = a + b
t3 = timer()

np.testing.assert_allclose(c, e)
print(f"MLIR : {t1 - t0}, numpy : {t3 - t2}")

