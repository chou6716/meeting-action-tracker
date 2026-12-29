# Meeting Action Tracker portfolio freeze 01

The `portfolio-freeze-01` tag records the private, local MVP used for the portfolio. The same tag in [AI_Projects](https://github.com/chou6716/AI_Projects/tree/portfolio-freeze-01) pins this exact tracker revision. The earlier [RC2 release notes](RELEASE_CANDIDATE.md) describe the historical 7,000-token recommendation. The current app warns **above 5,000 input tokens** and allows longer submissions.

## Presentation and evidence

- [Executive summary and technical review](presentations/Meeting%20Action%20Tracker%20_%20Executive%20summary%20and%20technical%20review.pptx) (53 slides)
- [Master deck and technical reference](presentations/Meeting%20Action%20Tracker%20_%20Master%20deck%20and%20technical%20reference.pptx) (97 slides)
- [Test results](evals/RESULTS.md), [conversational limitations](evals/CHECKPOINT_03.md) and [acceptance testing](evals/uat/README.md)
- [Financial dashboard](evals/uat/Meeting-value.html) and [Excel model](evals/uat/Meeting-value.xlsx)

One tester timed ten synthetic meetings. The manual baseline covered reading only. Assisted time included review and export. The projected return values reusable time under stated assumptions. A workplace pilot would need to verify those assumptions and account for deployment and operating expenses.

## Verification and handoff

The freeze used 186 passing unit tests, routing checks, five fixed graph simulations and a packaged browser walkthrough in Microsoft Edge with simulated provider responses. These checks did not rerun paid evaluations. No deployment was performed.

Follow [setup](RUN.md) and the [local walkthrough](START.md). For a screen recording, start with the saved sample and verify the exported follow-up against the reviewed cards. Review every card before sharing. Keep credentials, private notes and raw runs local.

For future development, create a new branch from this tag. Revisit conversational errors, architecture complexity and deployment controls before a private pilot. Keep this baseline unchanged for comparison.
