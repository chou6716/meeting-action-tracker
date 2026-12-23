# Duplicate checking with GPT-6 Luna

> Historical development experiment. The settings and recommendations below refer to the trial. See the [current MVP architecture](../PROJECT.md#current-system-design).

This experiment used fixed predictions from the proposed routing trial. Only the duplicate calls were live. Each run reused 28 meeting outputs across 14 synthetic cases. Each had 45 draft cards and 38 reference commitments. No holdout data was used.

| Metric | Python rules | Luna first run | Luna revised guard |
|---|---:|---:|---:|
| Duplicate calls | 0 | 16 | 16 |
| Cards removed | 5 | 5 | 6 |
| Final cards | 40 | 40 | 39 |
| Cards requiring confirmation | 10 | 11 | 10 |
| Remaining repeated commitments | 1 | 1 | 0 |
| Task identity precision | 37/40 | 37/40 | 37/39 |
| Task identity recall | 37/38 | 37/38 | 37/38 |

Luna grouped Ash's archive cards despite the acknowledgment before the commitment. The first run retained both distribution cards because only one carried an inferred recipient. In the second run the guard allowed missing recipient metadata when final task descriptions matched and the source passage was shared. Different known recipients still block a merge. The revised run averaged about 1.78 seconds per called meeting for the duplicate pass. Twelve outputs needed no call.

Manual review found no incorrect merges in the six revised groups. The two policy review merges kept approval separate. The other four combined repeated distribution, archiving, minutes and Marketing tasks. The budget reassignment still needed attention. The system added a recipient to one budget assignment, an error outside the task identity metric. See [original scoring](ROUTING_TRIAL.md).

These development examples were reused to tune the guard. The trial does not establish general accuracy. The model may still group distinct obligations sharing a passage. Test fresh examples of recurring commitments before release.
