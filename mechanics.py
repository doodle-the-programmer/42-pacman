WIDTH = 640
HEIGHT = 480


class Pacman():
    def __init__(self, maze: list) -> None:
        x = 5  # len(maze[0]) // 2
        y = 5  # len(maze) // 2
        print(x, y)
        self.maze = maze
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
        print("Nao ha parede")
        return False

    def update_location(self) -> None:
        directions = {"west": (-1, 0),
                      "south": (0, 1),
                      "east": (1, 0),
                      "north": (0, -1)}

        if self.check_wall() is False:
            self.coordinates = tuple(
                a + b for a, b in zip(
                    self.coordinates, 
                    directions[self.direction]
                    )
                )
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
