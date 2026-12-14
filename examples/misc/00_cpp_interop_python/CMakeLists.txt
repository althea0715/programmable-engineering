cmake_minimum_required (VERSION 4.0)

# Enable Hot Reload for MSVC compilers if supported.
if (POLICY CMP0141)
  cmake_policy(SET CMP0141 NEW)
  set(CMAKE_MSVC_DEBUG_INFORMATION_FORMAT "$<IF:$<AND:$<C_COMPILER_ID:MSVC>,$<CXX_COMPILER_ID:MSVC>>,$<$<CONFIG:Debug,RelWithDebInfo>:EditAndContinue>,$<$<CONFIG:Debug,RelWithDebInfo>:ProgramDatabase>>")
endif()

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