from mazegenerator import MazeGenerator
from input_file import read_config
from parse_map import convert_map_dict

maze = MazeGenerator((15, 15), False, (0, 0), (-1, -1), 0)
maze.generate()

print(maze.maze)
print(convert_map_dict(maze.maze))
# moves = [(0, -1, 1, 'N'), (1, 0, 2, 'E'), (0, 1, 4, 'S'), (-1, 0, 8, 'W')]

from test_mlx import test_visual
test_visual(maze.maze, 255, 0, 0)
config = read_config("config.json")
print(config)
