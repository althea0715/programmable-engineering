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

# OS X supports only forward-compatible core profiles from 3.2
glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)

glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, gl.GL_TRUE)

# Create a windowed mode window and its OpenGL context
window = glfw.create_window(int(width), int(height), window_name, None, None)
glfw.make_context_current(window)

if not window:
    glfw.terminate()
    print("Could not initialize Window")
    sys.exit(1)


imgui.create_context()
window = impl_glfw_init()
impl = GlfwRenderer(window)

show_custom_window = True
while not glfwWindowShouldClose(window):
    glfwPollEvents()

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
            rich_md.render(r"""
            # Hello, World
            Here is some *markdown* text, and a formula: $e^{i\pi} + 1 = 0$

            ![](images/world.png)

            ```python
            print("code blocks too")
            ```
            """)

            imgui.text("Example Text")
            if imgui.button("Hello"):
                print("World")
            _, app_state.text = imgui.input_text_multiline("Edit", app_state.text, imgui.ImVec2(200, 200))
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

    gl.glClearColor(1.0, 1.0, 1.0, 1)
    gl.glClear(gl.GL_COLOR_BUFFER_BIT)

    imgui.render()
    impl.render(imgui.get_draw_data())
    glfw.swap_buffers(window)

rich_md.destroy_context()
impl.shutdown()
glfw.terminate()
