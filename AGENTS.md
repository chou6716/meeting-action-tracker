# Working on Meeting Action Tracker

Read PROGRESS.md for current decisions and RUN.md for setup. Use PROJECT.md for the roadmap. Keep lessons small and explain behavior with concrete examples.

- Run `python -m unittest -v test_extraction` and `python evals/routing.py` after changes to extraction or review logic.
- Keep offline tests independent of the provider. Distinguish live experiments from fixed prediction replays in reports.
- Use synthetic development meetings for tuning. Reserve the holdout for release checks.
- Keep secrets, private notes and raw run artifacts out of version control. Publish only reviewed summaries.
