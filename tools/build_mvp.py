"""Build a portable, source-only MVP from a reviewed allowlist."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "runs" / "build" / "meeting-action-tracker.zip"
FILES = (
    "extraction_cost.py", "ui/index.html", "ui/app.js", "user_mode.py", "followup.py",
    "START.md", "requirements.txt", "app.py", "evals/routing.py",
    "batch_reconciliation.py", "commitments.py", "deadline_cues.py", "debate.py",
    "dedup.py", "graph_batching.py", "hybrid.py", "jaccard.py", "matching.py",
    "normalization.py", "orchestration.py", "reconciliation.py", "reviewer.py",
    "token_budget.py", "tracker_tracing.py", "density.py", "shadow.py",
)


def build():
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(ARCHIVE, "w", ZIP_DEFLATED) as package:
        for name in FILES:
            package.write(ROOT / name, "meeting-action-tracker/" + name)
    print(f"Packaged {len(FILES)} files in {ARCHIVE}")


if __name__ == "__main__":
    build()
