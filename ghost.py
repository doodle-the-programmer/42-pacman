import random
from abc import ABC, abstractmethod
from mechanics import Pacman


class Ghost(ABC):
    def __init__(self):
        self.new_coordinates = (0, 0)

    @abstractmethod
    def find_path(self, pacman: Pacman):
        pass

    @abstractmethod
    def update_coordinates(self):
        pass


class Ghost1(Ghost):
    def init(self) -> None:
        self.coordinates = (0, 0)

    def find_path(self, pacman) -> str:
        possible_moves = pacman.map[self.coordinates]
        choice = random.choice(possible_moves)
        self.new_coordinates = choice
        x, y = self.coordinates
        new_x, new_y = choice
        if new_x - x == 1:
            return "east"
        elif new_x - x == -1:
            return "west"
        elif new_y - y == 1:
            return "south"
        elif new_y - y == -1:
            return "north"
        else:
            raise ValueError("Cannot found possible moves to Ghost1")

    def update_coordinates(self) -> None:
        self.coordinates = self.new_coordinates
