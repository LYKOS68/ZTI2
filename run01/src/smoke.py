"""Portable Smoke-Prüfung für die ausgeführten ZTI-Stände.

Jeder aufgerufene Test muss einen sichtbaren Exit-Code liefern. Hardware- und
Syntheseprüfungen gehören nicht in diesen Pfad.
"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

SMOKE_TESTS = (
    "src/04_chrono-loop/loop.py",
    "src/05_zti-runner/test_zti_runner.py",
    "src/05_zti-runner/test_zti_repeatability.py",
    "src/05_zti-runner/test_ollama_zti.py",
    "src/05_zti-runner/test_zti_corrupt_library.py",
    "src/06_gatter-nachweis/gatter_nachweis.py",
    "src/06_gatter-nachweis/stufe2_vollstaendiger_abgleich.py",
    "src/07_fpga-hardware/sim_fpga_hardware.py",
    "experimente/h-sync/root_kernel.py",
)


def _check_plan_import() -> int:
    """REMOVE-Nachweis: plan.lies_text ist pipeline.lies_text (eine Quelle)."""
    sys.path.insert(0, str(ROOT / "src" / "02_pipeline-tools"))
    import pipeline as _pipeline
    import plan as _plan
    ok = _plan.lies_text is _pipeline.lies_text
    print(f"[SMOKE] plan.lies_text is pipeline.lies_text: {ok}")
    if not ok:
        print("[SMOKE] FEHLER: plan-Importcheck")
        return 1
    return 0


def main() -> int:
    if _check_plan_import() != 0:
        return 1
    for relative_path in SMOKE_TESTS:
        path = ROOT / relative_path
        print(f"[SMOKE] {relative_path}")
        result = subprocess.run([sys.executable, str(path)], cwd=ROOT)
        if result.returncode != 0:
            print(f"[SMOKE] FEHLER: Exit-Code {result.returncode}")
            return result.returncode
    print("[SMOKE] BESTANDEN: alle portablen Prüfungen erfolgreich")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
