import time

import math

import pygame

from mechanics import Pacman

# Keep these values aligned with the MLX test while tuning the renderer.
WIDTH = 1920
HEIGHT = 1920
MARGIN = 40
FPS = 60
FRAME_DURATION = 1 / FPS
LEVEL = 1
MOVE_FRAMES = 5  # / math.log2((LEVEL / 10) + 1)
MOVE_DURATION = MOVE_FRAMES / FPS
WALL_THICKNESS = 3
PACMAN_SCALE = 0.62

DIRECTION_KEYS = {
    pygame.K_w: "north",
    pygame.K_UP: "north",
    pygame.K_s: "south",
    pygame.K_DOWN: "south",
    pygame.K_a: "west",
    pygame.K_LEFT: "west",
    pygame.K_d: "east",
    pygame.K_RIGHT: "east",
}
DIRECTION_WALL_BITS = {"north": 1, "east": 2, "south": 4, "west": 8}


def test_visual(maze: list, r: int, g: int, b: int):
    """Display a maze and move Pacman using the same timing as the MLX test."""
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Testing")
    background = pygame.Surface((WIDTH, HEIGHT))
    background.fill((0, 0, 0))

    columns = len(maze[0])
    rows = len(maze)
    cell_width = (WIDTH - 2 * MARGIN) // columns
    cell_height = (HEIGHT - 2 * MARGIN) // rows
    maze_width = cell_width * columns
    maze_height = cell_height * rows
    origin_x = (WIDTH - maze_width) // 2
    origin_y = (HEIGHT - maze_height) // 2
    wall_color = (r, g, b)

    def draw_rect(surface, color, rect):
        """Rasterize a rectangle using only the pixel-write primitive."""
        x, y, width, height = rect
        for pixel_y in range(max(0, y), min(surface.get_height(), y + height)):
            for pixel_x in range(
                max(0, x), min(surface.get_width(), x + width)
            ):
                surface.set_at((pixel_x, pixel_y), color)

    def draw_maze():
        for y, row in enumerate(maze):
            for x, cell in enumerate(row):
                cell_x = origin_x + x * cell_width
                cell_y = origin_y + y * cell_height
                if cell & 8:
                    draw_rect(
                        background, wall_color,
                        (cell_x, cell_y, WALL_THICKNESS, cell_height),
                    )
                if cell & 4:
                    draw_rect(
                        background, wall_color,
                        (cell_x, cell_y + cell_height - WALL_THICKNESS,
                         cell_width, WALL_THICKNESS),
                    )
                if cell & 2:
                    draw_rect(
                        background, wall_color,
                        (cell_x + cell_width - WALL_THICKNESS, cell_y,
                         WALL_THICKNESS, cell_height),
                    )
                if cell & 1:
                    draw_rect(
                        background, wall_color,
                        (cell_x, cell_y, cell_width, WALL_THICKNESS),
                    )

        # Ensure a complete outer border even when maze edge bits are open.
        draw_rect(
            background, wall_color,
            (origin_x, origin_y, maze_width, WALL_THICKNESS),
        )
        draw_rect(
            background, wall_color,
            (origin_x, origin_y + maze_height - WALL_THICKNESS,
             maze_width, WALL_THICKNESS),
        )
        draw_rect(
            background, wall_color,
            (origin_x, origin_y, WALL_THICKNESS, maze_height),
        )
        draw_rect(
            background, wall_color,
            (origin_x + maze_width - WALL_THICKNESS, origin_y,
             WALL_THICKNESS, maze_height),
        )

    draw_maze()
    sprite_size = max(1, int(min(cell_width, cell_height) * PACMAN_SCALE))
    pacman_sprite = pygame.Surface((sprite_size, sprite_size))
    for pixel_y in range(sprite_size):
        for pixel_x in range(sprite_size):
            pacman_sprite.set_at((pixel_x, pixel_y), (0, 255, 0))

    pacman = Pacman(maze)
    move_start = pacman.coordinates
    move_target = pacman.coordinates
    move_elapsed = 0.0
    moving = False
    started_moving = False
    next_direction: str | None = None
    blocked_direction: str | None = None
    fps_frames = 0
    fps_elapsed = 0.0
    last_frame = time.monotonic()
    running = True

    try:
        while running:
            frame_start = time.monotonic()
            dt = frame_start - last_frame
            last_frame = frame_start

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    else:
                        direction = DIRECTION_KEYS.get(event.key)
                        if direction is not None:
                            next_direction = direction
                            started_moving = True

            if not running:
                break

            if moving:
                move_elapsed += dt
                if move_elapsed >= MOVE_DURATION:
                    move_elapsed = 0.0
                    move_start = move_target
                    moving = False

            if not moving and started_moving:
                if next_direction is not None:
                    x, y = pacman.coordinates
                    if not maze[y][x] & DIRECTION_WALL_BITS[next_direction]:
                        pacman.direction = next_direction
                        blocked_direction = None
                    next_direction = None

                if pacman.direction != blocked_direction:
                    move_start = pacman.coordinates
                    pacman.update_location()
                    move_target = pacman.coordinates
                    moving = move_target != move_start
                    if not moving:
                        blocked_direction = pacman.direction
                    else:
                        blocked_direction = None

            # The maze is static, so each frame only blits its cached surface.
            screen.blit(background, (0, 0))
            progress = (
                min(move_elapsed / MOVE_DURATION, 1.0) if moving else 0.0
            )
            grid_x = (
                move_start[0] + (move_target[0] - move_start[0]) * progress
            )
            grid_y = (
                move_start[1] + (move_target[1] - move_start[1]) * progress
            )
            sprite_x = round(
                origin_x + (grid_x + 0.5) * cell_width - sprite_size / 2
            )
            sprite_y = round(
                origin_y + (grid_y + 0.5) * cell_height - sprite_size / 2
            )
            screen.blit(pacman_sprite, (sprite_x, sprite_y))
            pygame.display.flip()

            fps_elapsed += dt
            if fps_elapsed >= 1.0:
                print(f"Frames drawn in the last second: {fps_frames}")
                fps_frames = 0
                fps_elapsed -= 1.0
            fps_frames += 1

            remaining = FRAME_DURATION - (time.monotonic() - frame_start)
            if remaining > 0:
                time.sleep(remaining)
    finally:
        pygame.quit()
