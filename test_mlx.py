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
FPS = 999
FRAME_DURATION = 1 / FPS
# Frames per cell at the target FPS. Lower this to make Pacman faster.
MOVE_FRAMES = 100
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

# Create the MLX connection and window. The maze and moving patch are images.
m = Mlx()
mlx_ptr = m.mlx_init()
win_ptr = m.mlx_new_window(mlx_ptr, WIDTH, HEIGHT, "Testing")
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

    background_img = m.mlx_new_image(mlx_ptr, WIDTH, HEIGHT)
    background_pixels, bpp, background_stride, fmt = (
        m.mlx_get_data_addr(background_img)
    )
    if bpp != 32 or fmt not in (0, 1):
        raise RuntimeError(
            f"Unsupported MLX image format: bpp={bpp}, fmt={fmt}"
        )
    bytes_per_pixel = bpp // 8

    # Format 0 is BGRA, while format 1 is ARGB.
    def color_bytes(red: int, green: int, blue: int) -> bytes:
        if fmt == 0:
            return bytes((blue, green, red, 255))
        return bytes((255, red, green, blue))

    wall_pixel = color_bytes(r, g, b)
    black_pixel = color_bytes(0, 0, 0)
    pacman_pixel = color_bytes(0, 255, 0)

    def write_rect(
        pixels, stride: int, width: int, height: int,
        x: int, y: int, rect_width: int, rect_height: int, color: bytes,
    ) -> None:
        left = max(0, x)
        top = max(0, y)
        right = min(width, x + rect_width)
        bottom = min(height, y + rect_height)
        if left >= right or top >= bottom:
            return

        row = color * (right - left)
        for row_y in range(top, bottom):
            offset = row_y * stride + left * bytes_per_pixel
            pixels[offset:offset + len(row)] = row

    # Draw the static maze into one MLX image and present it once.
    m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, background_img)
    background_row = black_pixel * WIDTH
    for row_y in range(HEIGHT):
        offset = row_y * background_stride
        background_pixels[offset:offset + len(background_row)] = background_row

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
    previous_sprite: tuple[int, int] | None = None

    def draw_maze(maze: list, r, g, b):
        # Draw each wall indicated by its cell's four wall bits.
        for y, row in enumerate(maze):
            for x, col in enumerate(row):
                cell_x = origin_x + x * len_cells_x
                cell_y = origin_y + y * len_cells_y
                if col & 8:
                    write_rect(
                        background_pixels, background_stride, WIDTH, HEIGHT,
                        cell_x, cell_y, WALL_THICKNESS, len_cells_y,
                        wall_pixel,
                    )
                if col & 4:
                    write_rect(
                        background_pixels, background_stride, WIDTH, HEIGHT,
                        cell_x, cell_y + len_cells_y - WALL_THICKNESS,
                        len_cells_x, WALL_THICKNESS, wall_pixel,
                    )
                if col & 2:
                    write_rect(
                        background_pixels, background_stride, WIDTH, HEIGHT,
                        cell_x + len_cells_x - WALL_THICKNESS, cell_y,
                        WALL_THICKNESS, len_cells_y, wall_pixel,
                    )
                if col & 1:
                    write_rect(
                        background_pixels, background_stride, WIDTH, HEIGHT,
                        cell_x, cell_y, len_cells_x, WALL_THICKNESS,
                        wall_pixel,
                    )

        # Always draw a complete outside border, even for an open-edge maze.
        write_rect(
            background_pixels, background_stride, WIDTH, HEIGHT,
            origin_x, origin_y, maze_width, WALL_THICKNESS, wall_pixel,
        )
        write_rect(
            background_pixels, background_stride, WIDTH, HEIGHT,
            origin_x, origin_y + maze_height - WALL_THICKNESS,
            maze_width, WALL_THICKNESS, wall_pixel,
        )
        write_rect(
            background_pixels, background_stride, WIDTH, HEIGHT,
            origin_x, origin_y, WALL_THICKNESS, maze_height, wall_pixel,
        )
        write_rect(
            background_pixels, background_stride, WIDTH, HEIGHT,
            origin_x + maze_width - WALL_THICKNESS, origin_y,
            WALL_THICKNESS, maze_height, wall_pixel,
        )

    draw_maze(maze, r, g, b)
    background_frame = bytes(background_pixels)
    m.mlx_put_image_to_window(mlx_ptr, win_ptr, background_img, 0, 0)
    last_frame = time.monotonic()

    sprite_size = max(1, int(min(len_cells_x, len_cells_y) * PACMAN_SCALE))
    patch_width = min(WIDTH, len_cells_x + sprite_size)
    patch_height = min(HEIGHT, len_cells_y + sprite_size)
    patch_images = [
        m.mlx_new_image(mlx_ptr, patch_width, patch_height),
        m.mlx_new_image(mlx_ptr, patch_width, patch_height),
    ]
    patch_buffers = [
        m.mlx_get_data_addr(image)[0] for image in patch_images
    ]
    patch_stride = m.mlx_get_data_addr(patch_images[0])[2]
    patch_index = 0

    def frame(param):
        global last_frame
        nonlocal move_start, move_target, move_elapsed, moving, previous_sprite
        nonlocal patch_index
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

        # Interpolate between cell centers for smooth movement at any FPS.
        progress = min(move_elapsed / MOVE_DURATION, 1.0) if moving else 0.0
        grid_x = move_start[0] + (move_target[0] - move_start[0]) * progress
        grid_y = move_start[1] + (move_target[1] - move_start[1]) * progress
        sprite_x = round(
            origin_x + (grid_x + 0.5) * len_cells_x - sprite_size / 2
        )
        sprite_y = round(
            origin_y + (grid_y + 0.5) * len_cells_y - sprite_size / 2
        )

        # Compose only the rectangle spanning the old and new sprite positions.
        old_x, old_y = previous_sprite or (sprite_x, sprite_y)
        union_x = min(old_x, sprite_x)
        union_y = min(old_y, sprite_y)
        union_width = max(old_x, sprite_x) + sprite_size - union_x
        union_height = max(old_y, sprite_y) + sprite_size - union_y
        patch_x = union_x - (patch_width - union_width) // 2
        patch_y = union_y - (patch_height - union_height) // 2
        patch_x = max(0, min(patch_x, WIDTH - patch_width))
        patch_y = max(0, min(patch_y, HEIGHT - patch_height))

        image_ptr = patch_images[patch_index]
        patch_pixels = patch_buffers[patch_index]
        m.mlx_sync(mlx_ptr, m.SYNC_IMAGE_WRITABLE, image_ptr)
        for row_y in range(patch_height):
            source = (
                (patch_y + row_y) * background_stride
                + patch_x * bytes_per_pixel
            )
            target = row_y * patch_stride
            length = patch_width * bytes_per_pixel
            patch_pixels[target:target + length] = background_frame[
                source:source + length
            ]

        write_rect(
            patch_pixels, patch_stride, patch_width, patch_height,
            sprite_x - patch_x, sprite_y - patch_y,
            sprite_size, sprite_size, pacman_pixel,
        )
        m.mlx_put_image_to_window(
            mlx_ptr, win_ptr, image_ptr, patch_x, patch_y
        )
        previous_sprite = (sprite_x, sprite_y)
        patch_index = 1 - patch_index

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
    for image_ptr in patch_images:
        m.mlx_destroy_image(mlx_ptr, image_ptr)
    m.mlx_destroy_image(mlx_ptr, background_img)
    m.mlx_destroy_window(mlx_ptr, win_ptr)
    m.mlx_release(mlx_ptr)
