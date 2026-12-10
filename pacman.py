from mazegenerator import MazeGenerator

maze = MazeGenerator((15, 15), False, (0, 0), (-1, -1), 0)
maze.generate()

print(maze.maze)
# moves = [(0, -1, 1, 'N'), (1, 0, 2, 'E'), (0, 1, 4, 'S'), (-1, 0, 8, 'W')]