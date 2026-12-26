"""Run engine tests and the existing server import preflight locally."""
import subprocess
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    commands = [
        *[["node", str(path.name)] for path in sorted(root.glob("test_engine*.cjs"))],
        [sys.executable, "-m", "unittest", "discover", "-p", "test_engine*.py"],
        [sys.executable, "-m", "engine_patch_pipeline"],
        [sys.executable, "-c", "import server"],
    ]
    for command in commands:
        result = subprocess.run(command, cwd=root, check=False)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
