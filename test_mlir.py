# %%

from ctypes import CDLL

module = CDLL("./example.dll")

func = module._mlir_ciface_CustomSum

