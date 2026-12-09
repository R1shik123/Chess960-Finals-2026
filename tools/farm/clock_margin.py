"""Print the literal signed HARD_MARGIN for a farm engine, without importing it."""

import ast
import sys
from pathlib import Path


def engine_margin(engine):
    path = Path(engine)
    if path.is_dir():
        path /= "bot.py"
    if not path.is_file():
        return None
    tree = ast.parse(path.read_text(), filename=str(path))
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and any(
            isinstance(name, ast.Name) and name.id == "HARD_MARGIN" for name in statement.targets
        ):
            value = ast.literal_eval(statement.value)
            if type(value) not in (int, float):
                raise ValueError(f"{path}: HARD_MARGIN must be numeric")
            return value
    return None


if __name__ == "__main__":
    margin = engine_margin(sys.argv[1])
    if margin is not None:
        print(round(margin * float(sys.argv[2]), 4))
