import time
from mlx import Mlx

WIDTH = 640
HEIGHT = 480
MAX_SIZE = 20

m = Mlx()
mlx_ptr = m.mlx_init()
win_ptr = m.mlx_new_window(mlx_ptr, WIDTH, HEIGHT, "Testing")
img_ptr = m.mlx_new_image(mlx_ptr, WIDTH, HEIGHT)
pixels, bpp, size_line, fmt = m.mlx_get_data_addr(img_ptr)

bytes_per_pixel = max(1, bpp // 8)
pressed = set()  # keys held right now
last = time.monotonic()
sq_x = 100.0
sq_y = 200.0
speed = 120.0


def put_pixel(x: int, y: int, r: int, g: int, b: int, a: int = 255):
    if x < 0 or y < 0 or x >= WIDTH or y >= HEIGHT:
        return
    idx = y * size_line + x * bytes_per_pixel
    if idx + 2 >= len(pixels):
        return

    pixels[idx] = b & 0xFF
    pixels[idx + 1] = g & 0xFF
    pixels[idx + 2] = r & 0xFF
    if bytes_per_pixel >= 4 and idx + 3 < len(pixels):
        pixels[idx + 3] = a & 0xFF


def draw_rect(x0: int, y0: int, w: int, h: int, r: int, g: int, b: int):
    for dy in range(h):
        for dx in range(w):
            put_pixel(x0 + dx, y0 + dy, r, g, b)


def frame(param):
    global last, sq_x, sq_y

    now = time.monotonic()
    dt = now - last  # seconds since last frame
    last = now

    square_size = 40

    if 119 in pressed or 65362 in pressed:
        sq_y -= speed * dt
    if 115 in pressed or 65364 in pressed:
        sq_y += speed * dt
    if 97 in pressed or 65361 in pressed:
        sq_x -= speed * dt
    if 100 in pressed or 65363 in pressed:
        sq_x += speed * dt

    m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, img_ptr)  # buffer is ours again
    pixels[:] = b"\x00" * len(pixels)  # clear to black

    draw_rect(int(sq_x), int(sq_y), square_size, square_size, 255, 220, 0)

    m.mlx_put_image_to_window(mlx_ptr, win_ptr, img_ptr, 0, 0)


def on_press(keycode, param):
    if keycode == 65307:  # ESC
        m.mlx_loop_exit(mlx_ptr)
        return 0
    pressed.add(keycode)
    return 0


def on_release(keycode, param):
    pressed.discard(keycode)
    return 0


def on_close(param):
    m.mlx_loop_exit(mlx_ptr)
    return 0


m.mlx_hook(win_ptr, 2, 1, on_press, None)  # KeyPress
m.mlx_hook(win_ptr, 3, 2, on_release, None)  # KeyRelease
m.mlx_hook(win_ptr, 33, 0, on_close, None)  # WindowClose
m.mlx_do_key_autorepeatoff(mlx_ptr)
m.mlx_loop_hook(mlx_ptr, frame, None)
m.mlx_loop(mlx_ptr)
m.mlx_destroy_image(mlx_ptr, img_ptr)
m.mlx_destroy_window(mlx_ptr, win_ptr)
m.mlx_release(mlx_ptr)
