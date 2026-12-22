"""Offline deadline routing diagnostic. All examples assume two blank deadlines."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deadline_cues import deadline_source

MEMO = "Tim: I'll send the memo to the client"
CUES = ['by Thursday','tomorrow','May 5','2027-01-05','5 pm','next week','within two days','within five business days','before Christmas','before our next board meeting','after the acquisition closes','by EOD','ASAP','by noon','in three weeks','by the end of the quarter','on 12/24/2026','by 14:30']
CONTROLS = [MEMO+'.','We may send it.',"I'll send yesterday's report.","I'll send the March report.","We discussed it on Tuesday. I'll send it.",'Please review ticket 407.']


def evaluate():
    missed = []
    flagged = []
    for cue in CUES:
        text = f"{MEMO} {cue}."
        source = deadline_source(text, [text])
        if not source:
            missed.append(cue)
    for text in CONTROLS:
        source = deadline_source(text, [text])
        if source:
            flagged.append(text)
    found = len(CUES) - len(missed)
    print(f"Detected {found}/{len(CUES)} timing cues, flagged {len(flagged)}/{len(CONTROLS)} controls")
    print("Missed", missed)
    print("False flags", flagged)


if __name__ == "__main__":
    evaluate()
