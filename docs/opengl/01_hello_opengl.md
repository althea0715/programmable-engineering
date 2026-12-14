# Hello OpenGL

C/C++ 기반 OpenGL 자료의 코드와 개념을 대응하기 위해 GLFW와 OpenGL을 사용하며, C/C++의 Tutorial을 쉽게 연동하기 위해 ModernGL은 사용하지 않습니다.

GLFW의 대안으로써 Pygame이 있으나, 상대적으로 무겁고 C/C++로 전환이 어렵습니다. 그리고 Python을 사용하는 이상 필연적으로 numpy를 회피할 수 없습니다. 그러나 좌표 변환 연산은 pyglm으로 일부를 넘길 수 있습니다. 이때, Python에서 사용할 수 있는 glm은 그냥 glm과 pyglm이 존재하는데 pyglm이 더 사용하기 편하므로 pyglm을 채택하였습니다. 버튼을 일일히 구현할 수 없습니다. imgui를 사용해봅시다.

```bash
uv add numpy PyOpenGL PyOpenGL_accelerate glfw pyglm imgui_bundle[glfw]
```

## 창 생성과 이벤트 루프

아래 예제가 최소 예제가 됩니다. GLFW로 창을 만들고 OpenGL 컨텍스트를 생성한 뒤, 이벤트 루프를 실행합니다. 이 단계에서는 도형을 그리지 않습니다.

```bash
uv run python "examples/opengl/01_hello_window.py"
```

```python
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
```

보통 위의 코드는 실 사례에는 적합하지 않으므로 함수나 클래스로 구성하는게 맞습니다. 게임을 만드는 것은 아니지만 다음과 같은 레퍼런스를 토대로 구조화를 진행을 하겠습니다.

- References : https://gameprogrammingpatterns.com/game-loop.html

```bash
uv run python "examples/opengl/02_hello_window_structure.py"
```

```python
import logging

from OpenGL.GL import *  # type: ignore
from glfw.GLFW import *  # type: ignore

# 로그를 설정합니다.
logger = logging.getLogger(__name__)


class Application:
    def __init__(self, title: str, width: int, height: int):

        # GLFW를 시작합니다.
        if not glfwInit():
            glfwTerminate()
            raise RuntimeError("GLFW 초기화에 실패하였습니다.")

        # OpenGL 4.6 Core Profile 컨텍스트를 요청합니다.
        glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4)
        glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 6)
        glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE)

        # 윈도우와 OpenGL 컨텍스트를 생성합니다.
        self.window = glfwCreateWindow(width, height, title, None, None)
        if not self.window:
            self.close()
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
        pass

    def close(self):
        if self.window:
            glfwDestroyWindow(self.window)
            self.window = None

        glfwTerminate()


def main():

    logger.setLevel(logging.DEBUG)

    update_hz = 60.0

    app = Application("프로그래머블 엔지니어링", 400, 300)
    try:
        app.loop(1.0 / update_hz)
    finally:
        app.close()


if __name__ == "__main__":
    main()
```

## 도형과 쉐이더

모든 그래픽 라이브러리를 처음 배울 때는 삼각형을 그립니다. 삼각형은 면적을 표현하는데 가장 작은 단위이기 때문입니다. 삼각형을 그리기 위한 최소 예제로 render 부분을 아래와 같이 바꾸면 동작합니다. 이 화면은 초록바탕에 하얀색 삼각형을 확인할 수 있습니다.

```bash
uv run python "examples/opengl/03_triangle_and_shader_00.py"
```

```python
def render(self, interpolation_alpha: float):
    # 숫자는 어차피 일렬로 저장하기 때문에 자동완성 편의상 이렇게 작성해도 됩니다.
    vertices = np.array(
        [
            [-0.5, -0.5, 0.0],
            [0.5, -0.5, 0.0],
            [0.0, 0.5, 0.0],
        ],
        dtype=np.float32,
    )

    # 데이터를 어디에 할당할지 정합니다.
    VAO = glGenVertexArrays(1)
    glBindVertexArray(VAO)

    # 버퍼를 만들고 vertices를 GPU에 할당합니다.
    VBO = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, VBO)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

    # VAO 설정을 합니다. 통상적으로 이런 수순으로 개발합니다. (VAO 만들고 VBO 만들고 VAO 설정)
    # c_void_p를 위해선 from ctype import c_void_p 가 필요합니다.
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 3 * vertices.itemsize, c_void_p(0))
    glEnableVertexAttribArray(0)

    # 바탕색을 만듭니다. 없으면 통상적으로 검은색인데, 허전하니 Learn OpenGL과 같게 만듭니다.
    glClearColor(0.2, 0.3, 0.3, 1.0)
    glClear(GL_COLOR_BUFFER_BIT)

    # 그립니다.
    glDrawArrays(GL_TRIANGLES, 0, 3)

    # 사용한 버퍼는 삭제합니다.
    glDeleteVertexArrays(1, [VAO])
    glDeleteBuffers(1, [VBO])
```

위 예제는 정말 최소 예제이며, 동작을 다음과 같이 한다는 것만 알려줄 뿐입니다. 또한 동일한 그림을 그림에도 불구하고 다시 할당하는 메모리 측면에서도 불합리한 설계입니다. 개념만 확인합니다. 일단 도형에 색을 넣어봅시다.

```bash
uv run python "examples/opengl/03_triangle_and_shader_01.py"
```

```glsl
// Vertex Shader
#version 460 core

layout(location = 0) in vec3 aPos;

void main() {
    // 나중에 언급하겠지만 보통 3D를 4개의 변수로 관리합니다.
    gl_Position = vec4(aPos.x, aPos.y, aPos.z, 1.0);
}
```

```glsl
// Fragment Shader
#version 460 core

out vec4 FragColor;

void main() {
    // RGBA 값을 차례로 입력할 수 있습니다.
    FragColor = vec4(1.0, 0.5, 0.2, 1.0);
}
```

앞의 삼각형 예제에 적용할 셰이더 코드입니다. 셰이더 프로그램을 만든 뒤, 렌더링할 때 활성화해야 합니다. 예제에선 단일 파일에 포함되어있습니다. 

```python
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
```

위의 쉐이더를 포함한 코드를 수행하면 주황색의 삼각형을 얻을 수 있습니다.

## 효율적인 Vertex 전달

도형의 최소의 요건인 삼각형을 그릴 때는 문제가 없지만 사각형부터 문제가 생깁니다. OpenGL은 삼각형밖에 그릴 수가 없다는 점을 상기하면서 사각형을 그리려면 다음과 같은 문제가 생깁니다.

```text

|
|
|

```