from parse_map import convert_map_dict
WIDTH = 640
HEIGHT = 480


class Pacman():
    def __init__(self, maze: list) -> None:
        x = len(maze[0]) // 2
        y = len(maze) // 2
        print(x, y)
        self.maze = maze
        self.map = convert_map_dict(maze)
        self.coordinates = (x, y)
        self.direction = "east"

    def check_wall(self) -> bool:
        x, y = self.coordinates
        walls = self.maze[y][x]
        if self.direction == "west" and (walls & 8):
            return True
        if self.direction == "south" and (walls & 4):
            return True
        if self.direction == "east" and (walls & 2):
            return True
        if self.direction == "north" and (walls & 1):
            return True
        return False

    def update_location(self) -> None:
        directions = {"west": (-1, 0),
                      "south": (0, 1),
                      "east": (1, 0),
                      "north": (0, -1)}

        if self.check_wall() is False:
            x, y = self.coordinates
            dx, dy = directions[self.direction]
            self.coordinates = (x + dx, y + dy)
        print(self.coordinates)

    def update_direction(self, dir: set) -> None:
        if "west" in dir and "east" not in dir:
            self.direction = "west"
        if "east" in dir and "west" not in dir:
            self.direction = "east"
        if "north" in dir and "south" not in dir:
            self.direction = "north"
        if "south" in dir and "north" not in dir:
            self.direction = "south"
