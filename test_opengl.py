import sys

import numpy as np

from OpenGL.GL import *
from glfw.GLFW import *
from imgui_bundle.python_backends.glfw_backend import GlfwRenderer
from imgui_bundle import imgui, implot, imgui_node_editor as ed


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

# ImGui & ImPlot 컨텍스트를 준비합니다.
imgui.create_context()
implot.create_context()
impl = GlfwRenderer(window)

# Node-Editer 설정을 준비합니다.
config = ed.Config()
config.settings_file = None
config.force_window_content_width_to_node_width = True
editor = ed.create_editor(config)

# RGBA 초기값
rgba = [0.5, 0.5, 0.5, 1.0]

# Scatter 데이터
xs = np.array([1, 2, 3])
ys = np.array([3, 1, 4])

io = imgui.get_io()
io.config_flags |= imgui.ConfigFlags_.docking_enable


while not glfwWindowShouldClose(window):
    # 이벤트를 처리합니다.
    glfwPollEvents()

    # ImGui 부분입니다.
    impl.process_inputs()
    imgui.new_frame()

    imgui.dock_space_over_viewport()

    # 초기값을 갱신하는 형태로 코드를 작성합니다.
    imgui.begin("Background")
    _, rgba = imgui.slider_float4("RGBA", rgba, 0.0, 1.0)
    imgui.end()

    # 임의의 Scatter Plot을 그립니다.
    imgui.begin("Plot")
    implot.begin_plot("aaa")
    implot.setup_axes("X Axis", "Y Axis")
    implot.setup_axes_limits(-1, 4, -1, 5)
    implot.plot_scatter("AAA", xs, ys)
    implot.end_plot()
    imgui.end()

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

    # 화면 색을 설정합니다.
    glClearColor(*rgba)
    glClear(GL_COLOR_BUFFER_BIT)

    # ImGui 렌더링을 진행합니다.
    imgui.render()
    impl.render(imgui.get_draw_data())

    # 화면 버퍼를 교환합니다.
    glfwSwapBuffers(window)

# ImGui와 GLFW를 정리합니다.
implot.destroy_context()
impl.shutdown()
glfwDestroyWindow(window)
glfwTerminate()
