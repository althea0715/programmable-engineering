# Hello OpenGL

C/C++ 기반 OpenGL 자료의 코드와 개념을 대응하기 위해 GLFW와 OpenGL을 사용하며, C/C++의 Tutorial을 쉽게 연동하기 위해 ModernGL은 사용하지 않습니다.

GLFW의 대안으로써 Pygame이 있으나, 상대적으로 무겁고 C/C++로 전환이 어렵습니다. 그리고 Python을 사용하는 이상 필연적으로 numpy를 회피할 수 없습니다. 그러나 좌표 변환 연산은 pyglm으로 일부를 넘길 수 있습니다. 이때, Python에서 사용할 수 있는 glm은 그냥 glm과 pyglm이 존재하는데 pyglm이 더 사용하기 편하므로 pyglm을 채택하였습니다. 버튼을 일일히 구현할 수 없습니다. imgui를 사용해봅시다.

```bash
uv add numpy PyOpenGL PyOpenGL_accelerate glfw pyglm imgui_bundle[glfw]
```

## ImGui

OpenGL을 배우기 가장 좋은 자료는 Learn OpenGL 입니다. OpenGL을 포함하여 모든 그래픽스 라이브러리들은 게임에 치중되어 있습니다. 게임은 사실 버튼이 없어도 되고 데이터 입력이 없어도 됩니다. 그러나 엔지니어링 툴을 만들 때는 항상 데이터 입력과 툴이 선행되어야합니다. 그래픽스 라이브러리는 그 다음 문제입니다. 그래서 일단 ImGui를 먼저 도입해볼까 합니다.

- https://github.com/pthom/imgui_bundle/blob/main/bindings/imgui_bundle/python_backends/examples/example_python_backend_glfw3.py

imgui_bundle의 github이며 이 예시는 C++ 라이브러리인 OpenGL과 ImGui를 Python향으로 작성해놔서 많은 C++로 구현된 자료와 비교하기 힘듭니다. 제가 상대적으로 간단하게 변형을 시켜봤습니다.

```bash
uv run examples/opengl/01_01_hello_imgui.py
```

```python
import sys

from OpenGL.GL import *
from glfw.GLFW import *
from imgui_bundle.python_backends.glfw_backend import GlfwRenderer
from imgui_bundle import imgui, imgui_ctx


width, height = 1280, 720
window_name = "minimal ImGui/GLFW3 example"

if not glfwInit():
    print("Could not initialize OpenGL context")
    sys.exit(1)

# 4.6 버젼은 2017년도에 나온 최선 OpenGL버젼입니다. 
# 정말 구형 컴퓨터 아니면 해당 버젼은 모두 지원합니다.
# OpenGL 4.6 Core Profile 컨텍스트를 요청합니다.
glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4)
glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 6)
glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_ANY_PROFILE)

# 화면을 준비합니다. 그와 동시에 종료 조건을 설정합니다.
window = glfwCreateWindow(width, height, window_name, None, None)
if not window:
    glfwTerminate()
    print("Could not initialize Window")
    sys.exit(1)

# 생성된 OpenGL 컨텍스트를 현재 스레드에 바인딩합니다.
glfwMakeContextCurrent(window)

# 불필요한 렌더링을 줄이기 위해 수직 동기화(VSync)를 활성화합니다.
glfwSwapInterval(1)

# ImGui 컨텍스트를 준비합니다.
imgui.create_context()
impl = GlfwRenderer(window)

show_custom_window = True
while not glfwWindowShouldClose(window):

    # 이벤트를 처리합니다.
    glfwPollEvents()

    # ImGui 부분입니다.
    impl.process_inputs()
    imgui.new_frame()
    imgui.show_demo_window()

    if imgui.begin_main_menu_bar():
        if imgui.begin_menu("File", True):
            clicked_quit, selected_quit = imgui.menu_item("Quit", "Cmd+Q", False, True)

            if clicked_quit:
                sys.exit(0)

            imgui.end_menu()
        imgui.end_main_menu_bar()

    if show_custom_window:
        imgui.set_next_window_size((400, 600))

        is_expand, show_custom_window = imgui.begin("Custom window", True)
        if is_expand:
            
            imgui.text("Example Text")
            
            io = imgui.get_io()
            imgui.text(f"""
            Keyboard modifiers:
                {io.key_ctrl=}
                {io.key_alt=}
                {io.key_shift=}
                {io.key_super=}""")

            if imgui.button("Open popup"):
                imgui.open_popup("my popup")
            with imgui_ctx.begin_popup_modal("my popup") as popup:
                if popup.visible:
                    imgui.text("Hello from popup!")
                    if imgui.button("Close popup"):
                        imgui.close_current_popup()

        imgui.end()

    # 화면 색을 설정합니다.
    glClearColor(1.0, 1.0, 1.0, 1.0)
    glClear(GL_COLOR_BUFFER_BIT)
    

    # ImGui 렌더링을 진행합니다.
    imgui.render()
    impl.render(imgui.get_draw_data())

    # 화면 버퍼를 교환합니다.
    glfwSwapBuffers(window)

# ImGui와 GLFW를 정리합니다.
impl.shutdown()
glfwDestroyWindow(window)
glfwTerminate()
```

해당 예제에서 ImGui를 어떤식으로 쓰는지는 알 수 있습니다만, 본질에서 다소 벗어나 있습니다. 화면색 변경만 할 수 있도록 간단한 UI만 남기겠습니다.

```bash
uv run examples/opengl/01_02_minimal_imgui.py
```

```python
import sys

from OpenGL.GL import *
from glfw.GLFW import *
from imgui_bundle.python_backends.glfw_backend import GlfwRenderer
from imgui_bundle import imgui


width, height = 1280, 720
window_name = "minimal ImGui/GLFW3 example"

if not glfwInit():
    print("Could not initialize OpenGL context")
    sys.exit(1)

# OpenGL 4.6 Core Profile 컨텍스트를 요청합니다.
glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4)
glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 6)
glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_ANY_PROFILE)

# 화면을 준비합니다. 그와 동시에 종료 조건을 설정합니다.
window = glfwCreateWindow(width, height, window_name, None, None)
if not window:
    glfwTerminate()
    print("Could not initialize Window")
    sys.exit(1)

# 생성된 OpenGL 컨텍스트를 현재 스레드에 바인딩합니다.
glfwMakeContextCurrent(window)

# 불필요한 렌더링을 줄이기 위해 수직 동기화(VSync)를 활성화합니다.
glfwSwapInterval(1)

# ImGui 컨텍스트를 준비합니다.
imgui.create_context()
impl = GlfwRenderer(window)

# RGBA 초기값
rgba = [0.5, 0.5, 0.5, 1.0]

while not glfwWindowShouldClose(window):
    # 이벤트를 처리합니다.
    glfwPollEvents()

    # ImGui 부분입니다.
    impl.process_inputs()
    imgui.new_frame()

    # 초기값을 갱신하는 형태로 코드를 작성합니다.
    imgui.begin("Background")
    _, rgba = imgui.slider_float4("RGBA", rgba, 0.0, 1.0)
    imgui.end()

    # 화면 색을 설정합니다.
    glClearColor(*rgba)
    glClear(GL_COLOR_BUFFER_BIT)

    # ImGui 렌더링을 진행합니다.
    imgui.render()
    impl.render(imgui.get_draw_data())

    # 화면 버퍼를 교환합니다.
    glfwSwapBuffers(window)

# ImGui와 GLFW를 정리합니다.
impl.shutdown()
glfwDestroyWindow(window)
glfwTerminate()
```

위 개발 방법은 사실 엔지니어링을 위한 툴 개발이라고 하긴 다소 어렵습니다. 왜냐하면 즉시모드 렌더링 특성상 GPU 자원을 계속 소모하기 때문입니다. 그러므로 우리는 렌더링 방법을 바꿀 필요가 있습니다.

- glfwPollEvents : 이벤트 없어도 그냥 루프가 동작합니다.
- glfwWaitEvents : 이벤트 있어야 루프가 동작합니다.
- glfwWaitEventsTimeout : 정해진 시간만큼만 기다렸다가 루프가 동작합니다.

즉, glfwWaitEvents를 활용하되, 화면의 버튼을 누르지 않더라도 갱신되게 하기 위해 glfwPostEmptyEvent를 사용해야합니다. 어떤 연산이 끝났고 시각화가 필요할때 해당 함수를 수행하면 됩니다. 고정된 결정을 할 필요는 없고 상황에 맞추면 됩니다. 이 글에선 glfwWaitEvents와 glfwPostEmptyEvent를 주력으로 사용합니다.

## Dock & Plot & Node

ImGui를 소개하는 이유는 Dock, Plot, Node가 존재하기 때문입니다. C++로 개발한다면 Qt도 해당 기능을 라이브러리로 사용할 수 있긴 하지만 Qt는 C++로 개발 했을 때 라이선스 이슈가 있을 뿐더러 개발 속도가 상당히 오래 걸립니다. 임의의 Plot 부터 사용법을 알아보겠습니다.

```bash
uv run examples/opengl/01_03_minimal_plot.py
```

```python
# 중략

# Scatter 데이터
xs = np.array([1, 2, 3])
ys = np.array([3, 1, 4])

while not glfwWindowShouldClose(window):

    # 이벤트를 처리합니다.
    glfwWaitEvents()

    # 중략

    # 임의의 Scatter Plot을 그립니다.
    imgui.begin("Plot")
    implot.begin_plot("aaa")
    implot.setup_axes("X Axis", "Y Axis")
    implot.setup_axes_limits(-1, 4, -1, 5)
    implot.plot_scatter("AAA", xs, ys)
    implot.end_plot()
    imgui.end()

    # 중략
```

이제는 화면을 구성할 수 있는 Dock을 설정해보겠습니다. imgui_bundle 튜토리얼에선 hello_imgui 라이브러리르 사용하는 것으로 설명하고 있는데 사실 굳이 그렇게 하지 않아도 됩니다.

```bash
uv run examples/opengl/01_04_minimal_dock.py
```

```python
# 중략

# Docking 설정을 진행합니다.
io = imgui.get_io()
io.config_flags |= imgui.ConfigFlags_.docking_enable

while not glfwWindowShouldClose(window):

    #중략

    # Docking 준비를 뷰포트를 설정합니다.
    imgui.dock_space_over_viewport()

    # 중략
```

docking을 열어둔 상태에서 위치 설정을 하고 닫게 되면 imgui.ini에 설정이 남아 다음에도 계속 해당 layout을 사용할 수 있습니다. 마지막으로 node-editer 예제를 확인해보겠습니다.

```bash
uv run examples/opengl/01_05_minimal_node.py
```

```python
# 중략

# Node-Editer 설정을 준비합니다.
config = ed.Config()
config.settings_file = None
config.force_window_content_width_to_node_width = True
editor = ed.create_editor(config)

# 중략

while not glfwWindowShouldClose(window):
   # 중략

    # Node Editor를 준비합니다. 
    # 저장 및 복원 전략으로 여러개의 노드 에디터를 대응합니다.
    imgui.begin("Node Editor")
    previus_editor = ed.get_current_editor()
    ed.set_current_editor(editor)
    ed.begin("Editer")  # 실제 화면상 표시는 되지 않습니다.

    # 여기에서 노드 개발합니다.

    ed.end()
    if previus_editor is not None:
        ed.set_current_editor(previus_editor)
    imgui.end()

    # 중략
```

이로써 우리는 왠만한 기능을 모두 갖춘 UI를 개발할 준비가 되었습니다.