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
