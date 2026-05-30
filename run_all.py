"""
run_all.py
──────────
Orchestrates the full Toei Animation analysis pipeline.

Run from the repository root:
    python run_all.py [--skip-fx] [--skip-pdf] [--skip-pipeline] [--skip-charts] [--skip-tests]

By default, runs everything:
    1. FX rate download (Yahoo Finance)
    2. PDF parsing (requires Keisu Shiryo PDFs in data/raw/pdfs/)
    3. Master dataset construction
    4. Chart generation
    5. Tests
"""

import argparse
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).parent
PYTHON = sys.executable

STEPS = [
    ("fx",       "src/01_toei_fx_calculator.py",       "FX rate download (Yahoo Finance)"),
    ("pdf",      "src/02_toei_pdf_parser.py",          "PDF parsing (Keisu Shiryo)"),
    ("pipeline", "src/03_toei_pipeline.py",            "Master dataset construction"),
    ("charts",   "src/charts/chart_illusion.py",       "Chart 1: Monetary Illusion"),
    ("charts",   "src/charts/chart_concentration.py",  "Chart 2: Concentration Risk"),
    ("charts",   "src/charts/chart_waterfall.py",      "Chart 3: Waterfall Decomposition"),
]


def run_step(script: str, label: str) -> int:
    """Run a single Python script as a subprocess from the repo root."""
    print(f"\n{'═' * 72}")
    print(f"  ▸ {label}")
    print(f"    Script: {script}")
    print('═' * 72)
    result = subprocess.run(
        [PYTHON, script],
        cwd=REPO_ROOT,
    )
    if result.returncode != 0:
        print(f"\n  ✗ Step failed (exit code {result.returncode}): {script}")
    return result.returncode


def run_tests() -> int:
    print(f"\n{'═' * 72}")
    print("  ▸ Tests: waterfall closure")
    print('═' * 72)
    result = subprocess.run(
        [PYTHON, "-m", "pytest", "tests/", "-v"],
        cwd=REPO_ROOT,
    )
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="Toei Animation analysis pipeline")
    parser.add_argument("--skip-fx",       action="store_true", help="Skip FX rate download")
    parser.add_argument("--skip-pdf",      action="store_true", help="Skip PDF parsing")
    parser.add_argument("--skip-pipeline", action="store_true", help="Skip master dataset build")
    parser.add_argument("--skip-charts",   action="store_true", help="Skip chart generation")
    parser.add_argument("--skip-tests",    action="store_true", help="Skip tests")
    args = parser.parse_args()

    skips = {
        "fx":       args.skip_fx,
        "pdf":      args.skip_pdf,
        "pipeline": args.skip_pipeline,
        "charts":   args.skip_charts,
    }

    print("\n╔══════════════════════════════════════════════════════════════════════╗")
    print("║   TOEI ANIMATION — Overseas Licensing Analysis Pipeline             ║")
    print("║   imDataa / P4.1                                                    ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")

    failed = []
    for category, script, label in STEPS:
        if skips.get(category):
            print(f"\n  ⊘ Skipped: {label}")
            continue
        rc = run_step(script, label)
        if rc != 0:
            failed.append(script)

    if not args.skip_tests:
        rc = run_tests()
        if rc != 0:
            failed.append("tests/")

    print(f"\n{'═' * 72}")
    if failed:
        print(f"  ✗ {len(failed)} step(s) failed: {failed}")
        sys.exit(1)
    else:
        print("  ✓ All steps completed successfully.")
        print('═' * 72 + "\n")


if __name__ == "__main__":
    main()
