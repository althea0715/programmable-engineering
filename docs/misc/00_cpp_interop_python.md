# C++ 애플리케이션에 Standalone Python 임베딩하기

## 개요

C++에 Python을 pybind11을 통하여 임베딩하는 방법을 소개하고자 합니다. 여기서 환경은 MSVC CMAKE이며 pybind11을 사용하였습니다.

C++ 프로젝트 폴더에 uv를 사용하여 `.venv`를 만들어 연동시켜보려는 등 많은 노력을 하였습니다. 그러나 배포를 목적으로 했을 때 사용자에게 파이썬을 설치하라고 요청함과 동시에 최악의 경우엔 라이브러리 설치 및 whl 제공 등 굉장히 불편한 사용감을 안주게 됩니다.

그래서 여러모로 알아보던 중 uv 개발진들이 만들어 둔 `python-build-standalone`를 활용하면 상대적으로 쉽게 배포를 준비할 수 있습니다. 해당 release 에선 왠만한 버젼과 환경의 Python이 제공되어 있으니 본인의 주 사용 버젼을 먼저 다운로드 받아 준비합니다.

- https://github.com/astral-sh/python-build-standalone/releases

window 환경을 대상으로 한다면 뒤에 `x86_64-pc-windows-msvc-install_only.tar.gz`가 붙어있는 버젼을 설치하면 됩니다. freethreaded 도 좋긴한데, 설치하게 될 라이브러리가 지원한다는 보장이 없습니다.

## 임베딩 준비

아래와 같은 폴더 구조를 만들어 두는게 가급적 편합니다. dist 폴더에 Python standalone 압축 파일을 해제하여 두면됩니다. 아래 서브 챕터에서 C++ 빌드 시에 필요한 파일을 제외하고 바이너리 파일을 dist로 이동시키는 CMAKE 명령어가 포함됩니다. dist 폴더가 배포의 대상이 됩니다.

```text
project/
├── CMakeLists.txt
├── build/ 
│   ├── x64-debug/          # MSVC에서 자동생성 하면 해당 폴더가 Debug 폴더가 됩니다.
│   └── x64-release/        # MSVC에서 자동생성 하면 해당 폴더가 Release 폴더가 됩니다.
├── src/                    # 통상적으로 추천하는 코드 위치입니다.
│   ├── core/
│   │   ├── engine.cpp
│   │   └── engine.h
│   └── main.cpp
└── dist/           
    ├── python/             # 해당 위치에 압축을 풀어 둡니다.
    │   ├── libs/
    │   │   └── python3.lib
	│   ├── python314.dll
    │   └── python.exe
    ├── pylib/              # Python 코드를 저장해둡니다. dist 폴더 내에 어떤 명칭을 두던 상관 없습니다.
    │       └── lib0/       # sys.path의 insert를 통해 경로를 지정해야하므로, 불필요한 폴더 깊이가 1회 필요합니다.
    │           ├── core/
    │           │   ├── __init__.py
    │           │   └── core.py     # lib0에서 사용할 서브 모듈 예제입니다.
    │           ├── __init__.py
    │           ├── lib0.py         # 일반적으로 Python을 Call 하고 Callback을 등록할 예제입니다.
    │           └── lib1.py         # EMBED를 만들고 사용하는 데 사용할 예제 입니다.
    ├── project.exe         # CMakeLists.txt 파일을 활용하여 바이너리를 해당 위치로 옮겨둡니다.
	└── python314.dll       # 설치한 Python에 따라 다르지만, Python 폴더에 있는 dll 파일을 복사해야합니다.
```

python 폴더로 이동하여 다음과 같은 명령어를 통해 pybind11을 설치합니다.

```bash
python.exe -m pip install pybind11
```

위와 같이 설치해야 standalone으로 받은 파이썬에 pybind11이 설치가 됩니다. 다른 라이브러리를 설치하더라도 해당 폴더에 가서 위와 같이 설치하면 됩니다.

## C++의 pybind11 최소 연동 예제

Python 연동 테스트를 위해 CMakeLists.txt 파일을 다음과 같이 작성합니다. Visual Studio 에서 CMAKE 프로젝트로 신규 프로젝트를 시작했을 때 자동으로 생성되는 내용에서 수정을 하였습니다. 다시 한번 상기하면, 보편적으로 설치된 Python이 아니라 standalone Python을 대상으로 진행하고 있으며 그로 인해 설정이 몇가지 추가됩니다. 만약 보편적으로 설치된 global Python을 사용하면 아래 설정들은 불필요합니다. 단, 그렇게 됐을 때 C++의 바이너리 파일에서 사용하는 Python에서 라이브러리는 모종의 종속성을 가지게 되는데 whl 파일을 제공하고 C++로 작성된 바이너리 파일은 Script에 내장하여 배포하는 전략이 존재할 수 있습니다. 필자도 항상 고민하는 부분이긴 합니다.

CMAKE_PREFIX_PATH 부분의 경로를 `python -m pybind11 --cmakedir`로 얻을 수는 있긴 하지만 저건 더 깊은 경로를 추천해줍니다.
find_package가 알아서 잘 찾아주니 믿읍시다.

```cmake
cmake_minimum_required (VERSION 4.0)

project ("cpp_interop_python")

# 실행 파일 및 Windows DLL의 기본 출력 경로를 지정합니다.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${PROJECT_SOURCE_DIR}/dist")

# FindPython이 사용할 Python 인터프리터를 명시적으로 지정합니다.
# pybind11의 CMake 패키지 탐색을 위해 설치 경로를 추가합니다.
# 외부 개발 환경에 종속적인 경로는 CMakePresets.json으로 분리할 수 있습니다.
set(Python_ROOT_DIR "${PROJECT_SOURCE_DIR}/dist/python")
set(CMAKE_PREFIX_PATH "${CMAKE_PREFIX_PATH};${Python_ROOT_DIR}/Lib/site-packages/pybind11")


# Python 인터프리터와 C++ 임베딩에 필요한 헤더 및 라이브러리를 탐색합니다.
# Development.Embed는 Python 확장 모듈(.pyd) 제작이 아닌
# C++ 애플리케이션 내 Python 인터프리터 임베딩을 위한 구성 요소입니다.
# 탐색 결과로 Python::Python 등의 Imported Target이 제공됩니다.
find_package(Python REQUIRED COMPONENTS Interpreter Development.Embed)
find_package(pybind11 REQUIRED)

# 기본적인 실행입니다.
add_executable(${PROJECT_NAME} "main.cpp")

# pybind11을 쓸 때는 다음과 같이 진행합니다. 
# 해당 내용은 pybind11을 사용하여 pyd 파일을 빌드하는 상황이 아닙니다.
target_link_libraries(${PROJECT_NAME} PRIVATE pybind11::embed)

# 일반 Python 설치본에는 Debug용 라이브러리가 포함되지 않을 수 있습니다.
# Debug 구성에서도 Release용 Python 라이브러리를 링크해야 하는 경우,
# Python::Python의 Debug 구성을 Release 구성으로 매핑합니다.
# 이 설정은 애플리케이션 자체의 빌드 구성을 변경하지 않습니다.
# set_target_properties(Python::Python PROPERTIES MAP_IMPORTED_CONFIG_DEBUG RELEASE)

# MSVC 및 CPP 관련 몇가지 설정을 진행합니다.
set_target_properties(${PROJECT_NAME} PROPERTIES
	CXX_STANDARD 23
	CXX_STANDARD_REQUIRED ON
	CXX_EXTENSIONS OFF
)

target_compile_options(${PROJECT_NAME} PRIVATE /utf-8 /EHsc)
```

이때 CPP 코드는 다음과 같이 작성할 수 있습니다. 파이썬의 내장함수인 print를 사용하는 최소한의 예제입니다.

```cpp
#include <filesystem>
#include <stdexcept>
#include <string>
#include <Windows.h>

#include <pybind11/embed.h>

const int MAX_SIZE = 32768;

namespace py = pybind11;

int main(int argc, char** argv) {

	// 실행 파일 경로 위치를 얻습니다. 	
	wchar_t buffer[MAX_SIZE];
	auto length = GetModuleFileNameW(nullptr, buffer, MAX_SIZE);

	if (length == 0 || MAX_SIZE <= length) throw std::runtime_error("Failed Get Executable Path");

	// 배포본에 포함된 Python 런타임의 루트 디렉터리를 지정합니다.
	auto rootdir = std::filesystem::path(buffer).parent_path();
    auto pythondir = rootdir / "python";

	// 시스템 Python 환경과 독립적인 초기화 구성을 생성합니다.
	PyConfig config;
	PyConfig_InitIsolatedConfig(&config);

	// 표준 라이브러리 및 모듈 탐색의 기준이 되는 Python Home을 설정합니다.
	PyStatus status = PyConfig_SetString(&config, &config.home, pythondir.c_str());

	if (PyStatus_Exception(status)) {
		std::string msg = status.err_msg ? status.err_msg : "Failed Python Configuration";
		PyConfig_Clear(&config);
		throw std::runtime_error(msg);
	}

	// 설정된 PyConfig를 기반으로 Python 인터프리터를 초기화합니다.
	// argc, argv를 Python의 sys.argv에 전달합니다.
	// pybind11에 의한 sys.path 자동 경로 추가는 비활성화합니다.
	py::scoped_interpreter interpreter{ &config, argc, argv, false };

	// 다른 스레드에서도 Python 인터프리터에 접근할 수 있도록 현재 스레드가 보유한 GIL을 해제합니다.	
	py::gil_scoped_release release;

	{
		// 파이썬 함수를 실행하기 전에 gil을 잡습니다. 
        // {} 에서 알아서 해제되어 release 상태로 돌아갑니다.
		py::gil_scoped_acquire gil;
		py::print("파이썬에서 수행되는 출력입니다.");
	}

	return 0;
}
```

## 초간단 파이썬 예제

총 4개의 파일을 만들어봅니다.

```text
lib0/
├── core/
│   ├── __init__.py     # core라는 서브 모듈 처리
│   └── core.py         # core라는 서브 모듈 실제 코드
├── __init__.py         # lib0이라는 메인 모듈 처리
└── lib0.py             # lib0이라는 메인 모듈 실제 코드
```

C++에서 Lib0을 읽어서 사용하는 예제입니다. 어떤 라이브러리들이 필요하면 위에서 pybind11 설치할 때처럼 설치하면 됩니다. 이 글에선 개념만 설명할 것이므로 코드 자체는 엄청 간결합니다. 

```python
# __init__.py
from .lib0 import Lib0

__all__ = ["Lib0"]
```

```python
# lib0.py
from .core import Core


class Lib0:
    def __init__(self, value: str):
        print("Lib0이 실행되었습니다.")
        self.value = value
        self.core = Core()

    def get_value(self) -> str:
        return self.value
```

```python
# core/__init__.py
from .core import Core

__all__ = ["Core"]
```

```python
# core/core.py
class Core:
    def __init__(self):
        print("Core가 실행되었습니다.")

    def calc(self, a: float, b: float) -> float:
        return a + b
```

## C++ 에서 Python 개인 모듈 파일 사용하기

gil을 잡은 상태에서 모듈을 Python에 등록하고 불러오는 과정은 상당히 직관적입니다. include가 추가로 필요합니다.

```cpp
#include <iostream>
#include <pybind11/stl.h>
```

예제 코드 또한 간결합니다.

```cpp
{
    // 파이썬 함수를 실행하기 전에 gil을 잡습니다. {} 에서 알아서 해제되어 release 상태로 돌아갑니다.
    py::gil_scoped_acquire gil;
    py::print("파이썬에서 수행되는 출력입니다.");

    // module 폴더를 등록합니다.
    auto sys = py::module_::import("sys");
    sys.attr("path").attr("insert")(0, (rootdir / "pylib").c_str());

    // path가 정상등록 됬는지 확인해봅니다.
    for (const auto& path : sys.attr("path")) std::cout << path.cast<std::string>() << std::endl;
    
    // pylib 폴더 아래 있는 lib0 모듈을 import 하면서 Lib0 클래스를 읽습니다.
    // 다른 모듈이 있다면 다른 모듈을 사용할 수 있습니다.
    auto cls_lib0 = py::module_::import("lib0").attr("Lib0");
    auto lib0 = cls_lib0(std::string("Call from C++"));

    // 파이썬 함수를 Call 합니다.
    auto res0 = lib0.attr("get_value")();
    std::cout << res0.cast<std::string>() << std::endl;

    auto res1 = lib0.attr("core").attr("calc")(1.2, 3.4);
    std::cout << res1.cast<double>() << std::endl;	
}
```

## C++ 함수 Python에 등록하기 

include가 추가로 필요합니다.

```cpp
#include <pybind11/functional.h>
```

`Lib0` 클래스에 아주 조금 손을 봅니다. callback을 등록하면 함수에 1을 넣어주는 아무런 의미가 없는 함수가 추가되었습니다.

```python
from typing import Callable
from .core import Core


class Lib0:
    def __init__(self, value: str):
        print("Lib0이 실행되었습니다.")
        self.value = value
        self.core = Core()
        self.callback: Callable[[int], int] | None = None

    def get_value(self) -> str:
        if self.callback:
            self.callback(1)
        return self.value

    def register(self, callback: Callable[[int], int]):
        self.callback = callback
```

Callback을 설정하는 C++ 코드를 작성합니다. 일부 발췌하여 작성하였습니다.

```cpp
// pylib 폴더 아래 있는 pylib 모듈을 import 하면서 PyLib 클래스를 읽습니다.
auto cls_lib0 = py::module_::import("lib0").attr("Lib0");
auto lib0 = cls_lib0(std::string("Call from C++"));

// Callback 함수를 등록합니다. std::function을 사용해야 자동 변형이 됩니다.
std::function<int(int)> callback = [](int v) { std::cout << "Input value : " << v << std::endl; return v + 1; };
lib0.attr("register")(callback);

// 파이썬 함수를 Call 합니다.
auto res0 = lib0.attr("get_value")();
std::cout << res0.cast<std::string>() << std::endl;

auto res1 = lib0.attr("core").attr("calc")(1.2, 3.4);
std::cout << res1.cast<double>() << std::endl;
```

이런 방식으로 Callback 까지 등록하면 어렵지 않게 C++과 Python 과의 데이터 통신이 어렵지 않게 진행될 수 있습니다.

## EMBED

지금까지는 Python 라이브러리를 어떻게 쓰는지에 집중했다면, C++에서 함수를 만들어서 Python에서 Call 하는 방법을 Callback 방식이 아닌 Embed 방식으로 진행해보겠습니다. 

EMBED 방식은 크게 Class와 Method 두 개로 구현됩니다. 먼저 쉬운 Method를 구현해보겠습니다. main 함수의 상단에 다음과 같이 작성할 수 있습니다.

```cpp
// Python에 MyEmbed 라는 모듈을 import 할 수 있습니다. 그 안에 get_value2라는 함수를 부를 수 있습니다.
PYBIND11_EMBEDDED_MODULE(MyEmbed, m) {
	m.def("get_value2", [](int a, int b) { return a * b; });
}
```

lib1.py 파일을 작성해보겠습니다.

```python
from MyEmbed import get_value2 

def call_get_value2(a:int, b:int) -> int:
    return get_value2(a, b)
```

`call_get_value2` 함수를 부를 C++ 코드는 다음과 같습니다. 위의 예제를 따라하면 됩니다.

```cpp
// C++에서 만든 함수를 사용하는 Python 함수를 부릅니다.
// __init__.py 에 등록을 하지 않았기 때문에 lib0.lib1 같은 경로로 탐색해야합니다.
auto call_get_value2 = py::module_::import("lib0.lib1").attr("call_get_value2");
auto res2 = call_get_value2(2, 3).cast<int>();
std::cout << res2 << std::endl;
```

위 함수를 수정을 어떻게 하느냐에 따라 Python을 C++에서 얻은 데이터를 기반으로 모종의 작업들을 진행할 수 있습니다. 조금 더 복잡한 상황에 대응하기 위해 Class를 만들어봅니다. `PYBIND11_EMBEDDED_MODULE`를 다시 사용합니다.

```cpp
// 임의의 Class를 만들었습니다.
class Calculator{
public:
	Calculator(int init) : m_init{ init } {}
	int CalcDouble() { return m_init * 2; }
	bool GetUse() { return m_use; }
	void SetUse(bool use) { m_use = use; }
private:
	int m_init;
	bool m_use = false;
};

PYBIND11_EMBEDDED_MODULE(MyEmbed, m) {
	py::class_<Calculator>(m, "Calculator")
		.def(py::init<int>())
		.def("CalcDouble", &Calculator::CalcDouble)
		.def_property("use", &Calculator::GetUse, &Calculator::SetUse);
}
```

lib1.py 파일을 추가로 작성해봅니다.

```python
from MyEmbed import Calculator

def use_calculator(calc: Calculator) -> int:
    calc.use = True     # 클래스 변수를 바꿔봅니다.
    return calc.CalcDouble()
```

C++에서 `use_calculator` 함수를 부를건데 인자가 `Calculator` 입니다. 그러므로 C++에서 해당 인자를 기입해서 호출해야합니다. 아래 다음과 같은 코드를 추가해봅니다.

```cpp
// 포인터로 안넘기면 Call By Value이므로 수정이 되서 오질 않습니다.
// Call By Reference를 유지하기 위해 Pointer를 사용합니다.
auto calc = std::make_unique<Calculator>(5);
auto use_calculator = py::module_::import("lib0.lib1").attr("use_calculator");
auto res3 = use_calculator(calc.get()).cast<int>();
std::cout << res3 << std::endl;
std::cout << std::boolalpha << calc->GetUse() << std::endl;
```

기술적으로 문제는 없는데 Python에서 해당 코드를 작성할 때 자동완성이 안되서 좀 번거롭습니다. lib1.py 파일이 있는 위치에 다음과 같은 파일을 만들어주면 자동완성도 지원하게 됩니다.

```python
# MyEmbed.pyi
def get_value2(a:int, b:int) -> int:...

class Calculator:
    use : bool
    def __init__(self, init:int) -> None: ...
    def CalcDouble(self) -> int :...
```

PYBIND11_EMBEDDED_MODULE 에서 좀 py::args를 활용하여 변수를 설정할 수 있지만, 너무 과한 엔지니어링입니다. 또한 pyi는 자동완성을 위한 명세일 뿐이니 너무 복잡하게 작성하는 것도 추천할 수 없습니다.

## 추가 사항

Python과 연동되는 코드를 작성할때는 가급적 add_library로 독립적으로 빌드하는 것이 좋으며, 특히 Pimpl 방식으로 구현하여 pybind11 및 python 헤더를 노출 하지 않는 테크닉을 사용하는 것을 추천합니다.

