#include <filesystem>
#include <stdexcept>
#include <string>
#include <Windows.h>

#include <iostream>

#include <pybind11/embed.h>
#include <pybind11/stl.h>
#include <pybind11/functional.h>

const int MAX_SIZE = 32768;

namespace py = pybind11;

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
	m.def("get_value2", [](int a, int b) { return a * b; });
	py::class_<Calculator>(m, "Calculator")
		.def(py::init<int>())
		.def("CalcDouble", &Calculator::CalcDouble)
		.def_property("use", &Calculator::GetUse, &Calculator::SetUse);
			
}

int main(int argc, char** argv) {

	// 실행 파일 경로 위치를 얻습니다. 	
	wchar_t buffer[MAX_SIZE];
	auto length = GetModuleFileNameW(nullptr, buffer, MAX_SIZE);

	if (length == 0 || MAX_SIZE <= length) throw std::runtime_error("Filed Get Executable Path");

	// 배포본에 포함된 Python 런타임의 루트 디렉터리를 지정합니다.
	auto rootdir = std::filesystem::path(buffer).parent_path();
	auto pythondir = rootdir / "python";

	// 시스템 Python 환경과 독립적인 초기화 구성을 생성합니다.
	PyConfig config;
	PyConfig_InitIsolatedConfig(&config);

	// 표준 라이브러리 및 모듈 탐색의 기준이 되는 Python Home을 설정합니다.
	PyStatus status = PyConfig_SetString(&config, &config.home, pythondir.c_str());

	if (PyStatus_Exception(status)) {
		std::string msg = status.err_msg ? status.err_msg : "Failed Python Configuation";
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
		// 파이썬 함수를 실행하기 전에 gil을 잡습니다. {} 에서 알아서 해제되어 release 상태로 돌아갑니다.
		py::gil_scoped_acquire gil;
		py::print("파이썬에서 수행되는 출력입니다.");

		// module 폴더를 등록합니다.
		auto sys = py::module_::import("sys");
		sys.attr("path").attr("insert")(0, (rootdir / "pylib").c_str());

		// path가 정상등록 됬는지 확인해봅니다.
		for (const auto& path : sys.attr("path")) {
			std::cout << path.cast<std::string>() << std::endl;
		}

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

		// C++에서 만든 함수를 사용하는 Python 함수를 부릅니다.
		// __init__.py 에 등록을 하지 않았기 때문에 lib0.lib1 같은 경로로 탐색해야합니다.
		auto call_get_value2 = py::module_::import("lib0.lib1").attr("call_get_value2");
		auto res2 = call_get_value2(2, 3).cast<int>();
		std::cout << res2 << std::endl;

		// 포인터로 안넘기면 Call By Value이므로 수정이 되서 오질 않습니다.
		// Call By Reference를 유지하기 위해 Pointer를 사용합니다.
		auto calc = std::make_unique<Calculator>(5);
		auto use_calculator = py::module_::import("lib0.lib1").attr("use_calculator");
		auto res3 = use_calculator(calc.get()).cast<int>();
		std::cout << res3 << std::endl;
		std::cout << std::boolalpha << calc->GetUse() << std::endl;
	}

	return 0;
}
