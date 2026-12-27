"""Every name that ADA's code uses must exist. A forgotten import only shows when that line runs, which can be ADA's start."""
import builtins
import dis
import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
MODULES = sorted(".".join(p.relative_to(ROOT).with_suffix("").parts) for p in (ROOT / "backend").rglob("*.py") if p.stem not in ("__init__", "__main__"))


def globals_of(code):
    yield from (i.argval for i in dis.get_instructions(code) if i.opname == "LOAD_GLOBAL")
    for inner in code.co_consts:
        if hasattr(inner, "co_code"):
            yield from globals_of(inner)


@pytest.mark.parametrize("name", MODULES)
def test_every_name_exists(name):
    module = importlib.import_module(name)
    code = compile(Path(module.__file__).read_text(encoding="utf-8"), name, "exec")
    assert {n for n in globals_of(code) if not hasattr(module, n) and not hasattr(builtins, n)} == set()
