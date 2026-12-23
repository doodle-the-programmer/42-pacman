def find_wall(number: int, dir: str) -> bool:
    dirs = {"west": 8,
            "south": 4,
            "east": 2,
            "north": 1
            }
    if number & dirs[dir]:
        return True
    else:
        return False


def convert_map_dict(maze: list[list]) -> dict:
    map = dict()
    len_lines = len(maze) - 1
    len_cols = len(maze[0]) - 1
    for i, row in enumerate(maze):
        for j, col in enumerate(row):
            conn = set()
            if i > 0 and not find_wall(col, "north"):
                conn.add((i - 1, j))
            if j > 0 and not find_wall(col, "west"):
                conn.add((i, j - 1))
            if len_lines > i and not find_wall(col, "south"):
                conn.add((i + 1, j))
            if len_cols > j and not find_wall(col, "east"):
                conn.add((i, j + 1))
            map[(i, j)] = conn

    return map
