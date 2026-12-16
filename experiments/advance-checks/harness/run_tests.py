"""python run_tests.py [--code DIR] <pytest arguments>: run pytest against DIR (default: code)."""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
args = sys.argv[1:]
code = "code"
if args[:1] == ["--code"]:
    code, args = args[1], args[2:]
paths = [str(root / code), str(root / "deps")]
sys.path[:0] = paths
os.environ.update(PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE="1",
                  PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
sys.dont_write_bytecode = True

import pytest  # noqa: E402

# A test that starts processes loads this file again in each one, and they must not run the tests.
if __name__ == "__main__":
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", *args]))
