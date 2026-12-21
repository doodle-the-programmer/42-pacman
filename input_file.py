import commentjson
from exceptions import ParseError, FieldError


def read_config(filename: str) -> dict | str:
    try:
        with open(filename, "r") as f:
            loaded = commentjson.load(f)
    except (ValueError,
            FileNotFoundError,
            commentjson.JSONLibraryException) as e:
        raise ParseError(f"Error: {e} occured when parsing/opening {filename}")

    return validate_config(loaded)


def validate_config(loaded: dict | str) -> dict | str:
    if (isinstance(loaded, str)):
        return loaded

    required: list[tuple] = [
        ("highscore_filename", [str]),
        ("level", [list, list, int]),
        ("lives", [int]),
        ("pacgum", [int]),
        ("points_per_pacgum", [int]),
        ("points_per_super_pacgum", [int]),
        ("points_per_ghost", [int]),
        ("seed", [int]),
        ("level_max_time", [int])
        ]

    # TODO: depth check should also check all members of the list
    for key, types in required:
        for depth, type in enumerate(types):
            value = loaded[key]
            cur_depth = depth
            while cur_depth > 0:
                try:
                    value = value[0]
                except IndexError:
                    raise FieldError(f"List of {key} invalid at depth {depth}")
                cur_depth -= 1
            if not isinstance(value, type):
                raise FieldError(f"Missing key, or wrong type for {key} {type}")

    return loaded
