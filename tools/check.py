"""check.py: the repo's one-command check, run by the pre-commit hook. Exit 0 only when every step passes.

Now: pytest without the `slow` marker (disc builds and emulator runs). Text lint joins once script/ exists."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-m", "not slow", "tests"],
                            cwd=ROOT).returncode)
