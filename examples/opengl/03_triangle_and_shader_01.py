import logging
import atexit

import numpy as np

from typing import cast
from enum import IntEnum
from ctypes import c_void_p

from OpenGL.GL import *  # type: ignore
from glfw.GLFW import *  # type: ignore

# 로그를 설정합니다.
logger = logging.getLogger(__name__)


VERTEX_SHADER_SOURCE = """
#version 460 core

layout(location = 0) in vec3 aPos;

void main() {
    gl_Position = vec4(aPos.x, aPos.y, aPos.z, 1.0);
}
"""


FRAGMENT_SHADER_SOURCE = """
#version 460 core

out vec4 FragColor;

void main() {
    FragColor = vec4(1.0, 0.5, 0.2, 1.0);
}
"""


class ShaderType(IntEnum):
    Vertex = GL_VERTEX_SHADER
    Fragment = GL_FRAGMENT_SHADER


class ShaderProgram:
    def __init__(self):

        # 각각 쉐이더 코드를 빌드합니다.
        vertex = self.build_shader(ShaderType.Vertex, VERTEX_SHADER_SOURCE)
        fragment = self.build_shader(ShaderType.Fragment, FRAGMENT_SHADER_SOURCE)

        # 쉐이더 코드를 연결합니다.
        self.program = glCreateProgram()
        glAttachShader(self.program, vertex)
        glAttachShader(self.program, fragment)
        glLinkProgram(self.program)

        # 사용한 쉐이더는 삭제합니다.
        glDeleteShader(vertex)
        glDeleteShader(fragment)

    def build_shader(self, flag: ShaderType, source: str) -> int:

        # 에러 처리가 필요하나 편의상 진행하지 않았습니다.
        shader = glCreateShader(flag)
        glShaderSource(shader, source)
        glCompileShader(shader)
        return cast(int, shader)

    def use(self):
        glUseProgram(self.program)

    def close(self):
        glDeleteProgram(self.program)


class Triangle:
    def __init__(self):

        # 숫자는 어차피 일렬로 저장하기 때문에 자동완성 편의상 이렇게 작성해도 됩니다.
        vertices = np.array(
            [
                [-0.5, -0.5, 0.0],
                [0.5, -0.5, 0.0],
                [0.0, 0.5, 0.0],
            ],
            dtype=np.float32,
        )

        self.VAO = glGenVertexArrays(1)
        glBindVertexArray(self.VAO)

        self.VBO = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 3 * vertices.itemsize, c_void_p(0))
        glEnableVertexAttribArray(0)

    def render(self):
        glDrawArrays(GL_TRIANGLES, 0, 3)

    def close(self):
        glDeleteVertexArrays(1, [self.VAO])
        glDeleteBuffers(1, [self.VBO])


class Application:
    def __init__(self, title: str, width: int, height: int):

        # GLFW를 시작합니다.
        if not glfwInit():
            raise RuntimeError("GLFW 초기화에 실패하였습니다.")

        # OpenGL 4.6 Core Profile 컨텍스트를 요청합니다.
        glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4)
        glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 6)
        glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE)

        # 윈도우와 OpenGL 컨텍스트를 생성합니다.
        self.window = glfwCreateWindow(width, height, title, None, None)
        if not self.window:
            raise RuntimeError("Window 생성에 실패하였습니다.")

        # 생성된 OpenGL 컨텍스트를 현재 스레드에 바인딩합니다.
        glfwMakeContextCurrent(self.window)

        # 불필요한 렌더링을 줄이기 위해 수직 동기화(VSync)를 활성화합니다.
        glfwSwapInterval(1)

    def loop(self, fixed_dt: float):

        if self.window is None:
            return

        if not fixed_dt > 0.0:
            raise ValueError("fixed dt는 반드시 양수여야합니다.")

        previous = glfwGetTime()
        lag = 0.0

        # 렌더링 루프를 수행합니다.
        while not glfwWindowShouldClose(self.window):
            # 이전 프레임으로부터 경과한 시간을 누적합니다.
            # 과도한 업데이트 누적을 방지하기 위해 경과 시간을 제한합니다.
            current = glfwGetTime()
            elapsed = min(current - previous, 0.25)
            lag += elapsed

            # 시스템 이벤트를 수집하고 사용자 입력을 처리합니다.
            glfwPollEvents()
            self.process_input()

            # 렌더링 주기와 독립적으로 고정 시간 간격의 상태 업데이트를 수행합니다.
            while lag >= fixed_dt:
                self.update(fixed_dt)
                lag -= fixed_dt

            # 남은 누적 시간으로 상태 보간 계수를 계산하여 렌더링합니다.
            # 상태 보간이 필요하지 않은 경우 보간 계수를 사용하지 않아도 됩니다.
            self.render(lag / fixed_dt)

            glfwSwapBuffers(self.window)

            previous = current

    def process_input(self):
        if self.window is None:
            return

        # ESC 누르면 렌더링 종료를 요청합니다.
        if glfwGetKey(self.window, GLFW_KEY_ESCAPE) == GLFW_PRESS:
            glfwSetWindowShouldClose(self.window, GLFW_TRUE)

    def update(self, dt: float):
        pass

    def render(self, interpolation_alpha: float):

        triangle = Triangle()
        program = ShaderProgram()

        glClearColor(0.2, 0.3, 0.3, 1.0)
        glClear(GL_COLOR_BUFFER_BIT)

        program.use()
        triangle.render()
        triangle.close()
        program.close()

    def close(self):
        if self.window:
            glfwDestroyWindow(self.window)
            self.window = None

        glfwTerminate()


def main():

    logger.setLevel(logging.DEBUG)

    app = Application("프로그래머블 엔지니어링", 400, 300)
    atexit.register(app.close)

    update_hz = 60.0
    app.loop(1.0 / update_hz)


if __name__ == "__main__":
    main()
