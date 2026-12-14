import sys
import logging
import atexit

from OpenGL.GL import *  # type: ignore
from glfw.GLFW import *  # type: ignore

# 로그를 설정합니다.
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# GLFW를 시작합니다. 종료 조건도 미리 표기해둡니다.
if not glfwInit():
    logger.fatal("GLFW 초기화에 실패하였습니다.")
    sys.exit(1)
atexit.register(glfwTerminate)

# OpenGL 4.6 Core Profile 컨텍스트를 요청합니다.
glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4)
glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 6)
glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE)

# 화면을 준비합니다. 그와 동시에 종료 조건도 미리 표기해둡니다.
window = glfwCreateWindow(400, 300, "프로그래머블 엔지니어링", None, None)
if not window:
    logger.fatal("Window 생성에 실패하였습니다.")
    sys.exit(1)
atexit.register(glfwDestroyWindow, window)

# 생성된 OpenGL 컨텍스트를 현재 스레드에 바인딩합니다.
glfwMakeContextCurrent(window)

# 불필요한 렌더링을 줄이기 위해 수직 동기화(VSync)를 활성화합니다.
glfwSwapInterval(1)


while not glfwWindowShouldClose(window):
    glfwPollEvents()
    # 해당 부분에 렌더링될 코드가 들어갑니다.
    glfwSwapBuffers(window)
