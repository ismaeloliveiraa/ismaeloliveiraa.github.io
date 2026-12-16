#!/usr/bin/env python3
"""Build completo do site: gera as paginas de benchmark e roda o MkDocs.

    uv run python scripts/build.py        # docs/benchmarks/*.md + site/ (MkDocs)
    uv run mkdocs serve                   # preview com reload (apos o build acima)

Fonte de verdade: data/runs/*.json (ver scripts/build_benchmarks.py).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_benchmarks  # noqa: E402


def main():
    build_benchmarks.generate()
    subprocess.run([sys.executable, "-m", "mkdocs", "build"], check=True, cwd=ROOT)
    print("Preview: uv run mkdocs serve   (ou: uv run python -m http.server --directory site 8000)")


if __name__ == "__main__":
    main()
