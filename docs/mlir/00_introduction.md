# MLIR

고속의 연산을 항상 꿈꾸는 엔지니어라면 한 번쯤 접해 볼 만한 프레임워크입니다. 이 글을 읽을 정도면 MLIR이 무언지 다 알고 계실 것이라 생각합니다. 설치부터가 난관인데 다음과 같은 순서로 진행하면 됩니다. 

1. git clone https://github.com/llvm/llvm-project.git
2. cd llvm-project
3. mkdir build && cd build
4. python -m pip install nanobind==2.9
5. cmake ../llvm -G Ninja -DLLVM_ENABLE_PROJECTS="mlir;clang;lld" -DLLVM_BUILD_EXAMPLES=ON -DLLVM_TARGETS_TO_BUILD="Native;NVPTX" -DCMAKE_BUILD_TYPE=Release -DLLVM_ENABLE_ASSERTIONS=ON -DMLIR_ENABLE_BINDINGS_PYTHON=ON -DCMAKE_INSTALL_PREFIX="../install"
6. cmake --build . --parallel
7. cmake --install .

cmake가 사용할 python을 정확히 명기하는게 좋긴한데, CMake는 PATH에서 Python을 찾습니다. Python이 여러 개라면 의도한 실행 파일을 사용하도록 확인해야 합니다. 또한 mlir 버전마다 다르겠지만 nanobind==2.9 이런 식으로 정확한 버전이 필요합니다. 제가 빌드한 버전은 2.9가 필요했습니다. 

이제 파이썬을 연동해야합니다. mlir을 빌드할 때는 nanobind가 필요한데, 파이썬에서 사용할 수 있게 하려면 몇 개의 라이브러리가 필요합니다. 공식 문서에서는 requirements.txt를 설치하라는데 경험상 numpy와 nanobind만 있어도 사용이 가능했습니다. 또한 가상환경을 설정하라는데 저는 개인적으로 불필요하다고 생각합니다. mlir을 특정 가상환경에 맞춰야하기도 하거니와 하단에 작성하겠지만, mlir을 whl 같은 형태로 직접 설치하는게 아니라 PYTHONPATH에 등록하는 형태라서 어차피 모든 가상환경에 적용됩ㄴ디ㅏ. 즉, 파이썬 설치한 곳에 nanobind, numpy 설치하고 각자의 가상환경에서 사용하는 형태를 띄는 것이 좋지 않을까 합니다.

- 공식문서 : https://mlir.llvm.org/docs/Bindings/Python/

일단 설치해봅니다. 아래 수순대로 진행하겠습니다.

1. python -m pip install numpy
2. cmake --build . --target check-mlir-python

다양한 환경에서 진행했을 때 인코딩 문제가 발생할 수 있습니다. 문제가 난 파일을 여는 코드에 encoding="utf-8"을 지정하는 것이 호환성 있는 해결법입니다. (python 3.15 부터는 인코딩 기본이 UTF-8이라 문제가 없습니다.)

추가로 특별하게 할 건 없고 현재 프로젝트에서 build된 폴더에서 `tools\mlir\python_packages\mlir_core` 경로를 PYTHONPATH에 환경변수로 등록하면 됩니다. 만약에 위의 예제를 C 드라이브에 했다면 `C:\llvm-project\build\tools\mlir\python_packages\mlir_core` 가 될겁니다.
또한 결과적으로 Build를 수행하게 될 건데 환경 변수로 `C:\llvm-project\install\bin`까지 해주면 상대적으로 편리합니다.

파이썬으로 아래 예제가 수행되면 정상적으로 설치된 것으로 파악할 수 있습니다.

```python
from mlir.ir import Context, Location, Module, InsertionPoint, F32Type
from mlir.dialects import arith

with Context(), Location.unknown():
    module = Module.create()
    f32 = F32Type.get()

    with InsertionPoint(module.body):
        a = arith.ConstantOp(f32, 1.0)
        b = arith.ConstantOp(f32, 2.0)

        c = arith.AddFOp(a.result, b.result)

    print(module)
```