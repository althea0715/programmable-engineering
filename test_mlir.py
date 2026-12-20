# %%
import numpy as np

from my_library import custom_sum

N = 99999
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)

custom_sum(a, b, c)

np.testing.assert_allclose(a + b, c)

# %%

import numpy as np

from timeit import default_timer as timer
from my_library import custom_sum

N = 99
a = np.random.random(N).astype(np.float64)
b = np.random.random(N).astype(np.float64)
c = np.empty_like(a)
e = np.empty_like(a)

t0 = timer()
custom_sum(a, b, c)
t1 = timer()

t2 = timer()
np.add(a, b, out=e)
t3 = timer()

np.testing.assert_allclose(c, e)
print(t1 - t0, t3 - t2)
