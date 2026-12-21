import time
from mlx import Mlx
from mechanics import Pacman

# TUNING SETTINGS: start here when adjusting the test window or movement.
# Window dimensions in pixels. The maze is centered inside this area.
WIDTH = 1920
HEIGHT = 1920
# Empty space between the window edge and maze border, in pixels.
MARGIN = 40
# Target render rate. This is a cap; actual FPS depends on the machine.
FPS = 45
FRAME_DURATION = 1 / FPS
# Frames per cell at the target FPS. Lower this to make Pacman faster.
MOVE_FRAMES = 10
# Keep movement time-based so it stays smooth if actual FPS varies.
MOVE_DURATION = MOVE_FRAMES / FPS
# Maze line thickness in pixels.
WALL_THICKNESS = 3
# Pacman width/height as a fraction of the smaller cell dimension.
PACMAN_SCALE = 0.62

# X11 keycodes for WASD and arrow keys, used to request the next direction.
DIRECTION_KEYS = {
    119: "north", 65362: "north",
    115: "south", 65364: "south",
    97: "west", 65361: "west",
    100: "east", 65363: "east",
}
# Maze cell wall bits: top=1, right=2, bottom=4, left=8.
DIRECTION_WALL_BITS = {"north": 1, "east": 2, "south": 4, "west": 8}

# Alternate two images so rendering can overlap native image consumption.
m = Mlx()
mlx_ptr = m.mlx_init()
win_ptr = m.mlx_new_window(mlx_ptr, WIDTH, HEIGHT, "Testing")
img_ptrs = [
    m.mlx_new_image(mlx_ptr, WIDTH, HEIGHT),
    m.mlx_new_image(mlx_ptr, WIDTH, HEIGHT),
]
pixels, bpp, size_line, fmt = m.mlx_get_data_addr(img_ptrs[0])
image_buffers = [pixels, m.mlx_get_data_addr(img_ptrs[1])[0]]

bytes_per_pixel = max(1, bpp // 8)
# The image is 32-bit on this MLX build. Keep alpha opaque when clearing it,
# otherwise transparent pixels can reveal the previous window contents.
clear_frame = bytearray(len(pixels))
if bytes_per_pixel == 4:
    clear_frame[3::4] = b"\xff" * (len(clear_frame) // 4)
last_frame = time.monotonic()


def test_visual(maze: list, r: int, g: int, b: int):
    global last_frame

    # Fit whole cells inside the margins, then center the resulting grid.
    columns = len(maze[0])
    rows = len(maze)
    len_cells_x = (WIDTH - 2 * MARGIN) // columns
    len_cells_y = (HEIGHT - 2 * MARGIN) // rows
    maze_width = len_cells_x * columns
    maze_height = len_cells_y * rows
    origin_x = (WIDTH - maze_width) // 2
    origin_y = (HEIGHT - maze_height) // 2
    p = Pacman(maze)

    # Keep logical cell endpoints separate from the interpolated draw position.
    move_start = p.coordinates
    move_target = p.coordinates
    move_elapsed = 0.0
    moving = False
    started_moving = False
    next_direction: str | None = None
    blocked_direction: str | None = None
    fps_frames = 0
    fps_elapsed = 0.0
    previous_sprites = [None] * len(img_ptrs)
    buffer_index = 0

    def put_pixel(x: int, y: int, r: int, g: int, b: int, a: int = 255):
        # Ignore off-screen pixels and write in the image's B, G, R, A order.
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
        # Rectangles are the shared primitive for maze walls and Pacman.
        for dy in range(h):
            for dx in range(w):
                put_pixel(x0 + dx, y0 + dy, r, g, b)

    def draw_maze(maze: list, r, g, b):
        # Draw each wall indicated by its cell's four wall bits.
        for y, row in enumerate(maze):
            for x, col in enumerate(row):
                cell_x = origin_x + x * len_cells_x
                cell_y = origin_y + y * len_cells_y
                if col & 8:
                    draw_rect(cell_x, cell_y, WALL_THICKNESS,
                              len_cells_y, r, g, b)
                if col & 4:
                    draw_rect(cell_x, cell_y + len_cells_y - WALL_THICKNESS,
                              len_cells_x, WALL_THICKNESS, r, g, b)
                if col & 2:
                    draw_rect(cell_x + len_cells_x - WALL_THICKNESS, cell_y,
                              WALL_THICKNESS, len_cells_y, r, g, b)
                if col & 1:
                    draw_rect(cell_x, cell_y, len_cells_x, WALL_THICKNESS,
                              r, g, b)

        # Always draw a complete outside border, even for an open-edge maze.
        draw_rect(origin_x, origin_y, maze_width, WALL_THICKNESS, r, g, b)
        draw_rect(origin_x, origin_y + maze_height - WALL_THICKNESS,
                  maze_width, WALL_THICKNESS, r, g, b)
        draw_rect(origin_x, origin_y, WALL_THICKNESS, maze_height, r, g, b)
        draw_rect(origin_x + maze_width - WALL_THICKNESS, origin_y,
                  WALL_THICKNESS, maze_height, r, g, b)

    # Rasterize the maze once, then seed both buffers with the same background.
    m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, img_ptrs[0])
    pixels[:] = clear_frame
    draw_maze(maze, r, g, b)
    background_frame = bytes(pixels)
    m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, img_ptrs[1])
    image_buffers[1][:] = background_frame
    last_frame = time.monotonic()

    def draw_pacman(grid_x, grid_y, r, g, b):
        # Center a smaller square in the current, possibly fractional, cell.
        size = max(1, int(min(len_cells_x, len_cells_y) * PACMAN_SCALE))
        x = round(origin_x + (grid_x + 0.5) * len_cells_x - size / 2)
        y = round(origin_y + (grid_y + 0.5) * len_cells_y - size / 2)
        left = max(0, x)
        top = max(0, y)
        right = min(WIDTH, x + size)
        bottom = min(HEIGHT, y + size)
        sprite_width = max(0, right - left)
        sprite_height = max(0, bottom - top)

        if bytes_per_pixel < 3:
            draw_rect(x, y, size, size, r, g, b)
        elif sprite_width and sprite_height:
            color = bytearray(bytes_per_pixel)
            color[:3] = bytes((b & 0xFF, g & 0xFF, r & 0xFF))
            if bytes_per_pixel >= 4:
                color[3] = 255
            row = bytes(color) * sprite_width
            row_size = sprite_width * bytes_per_pixel
            for row_y in range(top, bottom):
                start = row_y * size_line + left * bytes_per_pixel
                pixels[start:start + row_size] = row

        return left, top, sprite_width, sprite_height

    def frame(param):
        global last_frame, pixels
        nonlocal move_start, move_target, move_elapsed, moving, buffer_index
        nonlocal blocked_direction, next_direction, fps_frames, fps_elapsed

        frame_start = time.monotonic()
        # Use real elapsed time rather than assuming every callback is on time.
        dt = frame_start - last_frame
        last_frame = frame_start

        # Complete a cell move after MOVE_DURATION seconds have elapsed.
        if moving:
            move_elapsed += dt
            if move_elapsed >= MOVE_DURATION:
                move_elapsed = 0.0
                move_start = move_target
                moving = False

        if not moving and started_moving:
            # Consume only the latest buffered turn, and only if that passage
            # is open. If it is blocked, keep the current direction instead.
            if next_direction is not None:
                x, y = p.coordinates
                if not maze[y][x] & DIRECTION_WALL_BITS[next_direction]:
                    p.direction = next_direction
                    blocked_direction = None
                next_direction = None
            if p.direction != blocked_direction:
                move_start = p.coordinates
                p.update_location()
                move_target = p.coordinates
                moving = move_target != move_start
                if not moving:
                    blocked_direction = p.direction
                else:
                    blocked_direction = None

        # Select a buffer and wait only for that image to become writable.
        image_index = buffer_index
        image_ptr = img_ptrs[image_index]
        pixels = image_buffers[image_index]
        m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, image_ptr)

        # Restore this buffer's old sprite from the cached maze to prevent
        # trails.
        previous_sprite = previous_sprites[image_index]
        if previous_sprite is not None:
            sprite_x, sprite_y, sprite_width, sprite_height = previous_sprite
            for row in range(sprite_y, sprite_y + sprite_height):
                start = row * size_line + sprite_x * bytes_per_pixel
                end = start + sprite_width * bytes_per_pixel
                pixels[start:end] = background_frame[start:end]
        # Interpolate between cell centers for smooth movement at any FPS.
        progress = min(move_elapsed / MOVE_DURATION, 1.0) if moving else 0.0
        grid_x = move_start[0] + (move_target[0] - move_start[0]) * progress
        grid_y = move_start[1] + (move_target[1] - move_start[1]) * progress
        previous_sprites[image_index] = draw_pacman(grid_x, grid_y, 0, 255, 0)
        m.mlx_put_image_to_window(mlx_ptr, win_ptr, image_ptr, 0, 0)
        buffer_index = 1 - image_index

        # Report actual rendered frames for each elapsed one-second window.
        fps_elapsed += dt
        if fps_elapsed >= 1.0:
            print(f"Frames drawn in the last second: {fps_frames}")
            fps_frames = 0
            fps_elapsed -= 1.0
        fps_frames += 1

        # Sleep only for the unused part of the target frame budget.
        remaining = FRAME_DURATION - (time.monotonic() - frame_start)
        if remaining > 0:
            time.sleep(remaining)

    def on_press(keycode, param):
        nonlocal next_direction, started_moving

        if keycode == 65307:  # ESC
            m.mlx_loop_exit(mlx_ptr)
            return 0
        direction = DIRECTION_KEYS.get(keycode)
        if direction is not None:
            # New presses replace the pending turn until the next cell
            # boundary.
            next_direction = direction
            started_moving = True
        return 0

    def on_close(param):
        m.mlx_loop_exit(mlx_ptr)
        return 0

    # Register movement, window-close, and per-frame callbacks.
    m.mlx_hook(win_ptr, 2, 1, on_press, None)  # KeyPress
    m.mlx_hook(win_ptr, 33, 0, on_close, None)  # WindowClose
    m.mlx_do_key_autorepeatoff(mlx_ptr)
    m.mlx_loop_hook(mlx_ptr, frame, None)
    m.mlx_loop(mlx_ptr)
    # Release native resources after the loop exits.
    for image_ptr in img_ptrs:
        m.mlx_destroy_image(mlx_ptr, image_ptr)
    m.mlx_destroy_window(mlx_ptr, win_ptr)
    m.mlx_release(mlx_ptr)
