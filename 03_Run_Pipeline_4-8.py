"""
Run Pipeline Steps 4 → 8
Runs the full processing pipeline in order:
  04_Process_Zip_Selection.py
  06_Transform_Geometries.py
  07_Trim_Zips.py
  09_json_viewer.py  (always opens at end)

Stops immediately and prints the error if any step fails.
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "04_Process_Zip_Selection.py",
    "06_Transform_Geometries.py",
    "07_Trim_Zips.py",
    "09_json_viewer.py",
]

def run_step(script: str) -> None:
    script_path = Path(__file__).parent / script
    if not script_path.exists():
        print(f"\n❌ Script not found: {script}")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"▶  Running: {script}")
    print(f"{'='*60}")

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(script_path.parent),
    )

    if result.returncode != 0:
        print(f"\n{'='*60}")
        print(f"❌ FAILED: {script}  (exit code {result.returncode})")
        print(f"   Pipeline stopped. Fix the error above and re-run.")
        print(f"{'='*60}")
        sys.exit(result.returncode)

    print(f"\n✓  Completed: {script}")


def main():
    print("=" * 60)
    print("  TopoJSON Pipeline  —  Steps 4 → 8")
    print("=" * 60)

    for script in SCRIPTS:
        run_step(script)

    print(f"\n{'='*60}")
    print("✅  ALL STEPS COMPLETE!")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()