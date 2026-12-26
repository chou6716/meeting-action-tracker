# Weekly incremental business value — baseline formula

This is the agreed reference calculation before selecting business planning assumptions. Keep it fixed and record future scenarios separately. The unit is expected USD per eligible meeting organizer per working week. Count each meeting once, regardless of attendance.

## Formula

**Weekly value = realized productivity benefit − weekly API expense**

```text
Processed meetings per week = F × A
C_weekly = F × A × C_meeting
V_weekly = F × A × (T_h × H × R) − C_weekly
V_total  = N × W × V_weekly
```

Adoption affects both the benefit and the API expense. Productivity realization affects only the benefit. If rates vary by week, calculate each week's value separately and sum the results.

## Reference settings

| Symbol | Meaning | Reference value |
|---|---|---:|
| F | Eligible meetings organized per employee per week | 1 |
| N | Eligible organizers | 1 |
| W | Working weeks | 1 |
| A | Share of eligible meetings processed with the app | 1% (0.01) |
| R | Share of recovered time put to productive use | 1% (0.01) |
| H | Illustrative hourly labor cost, adjustable | $50/hour |

The two 1% settings are independent reference inputs. Neither was measured in testing. With one eligible meeting, 1% adoption represents one processed meeting per 100 comparable opportunities on average. An individual meeting is either processed or skipped.

## Measured inputs

Use arithmetic averages from [the manual test log](Manual-test-log_complete.csv), U01–U10 only. Exclude the external interview U11. The tester deliberately timed reading alone to favor manual work. The assisted timer included review and export. Manual follow-up preparation was unmeasured.

| Input | Calculation | Value |
|---|---|---:|
| Mean manual reading time | Average of manual seconds | 871.4 s |
| Mean assisted time | Average of assisted seconds | 85.6 s |
| Mean time difference | 871.4 − 85.6 | 785.8 s |
| T_h | (871.4 − 85.6) ÷ 3,600 | 0.218277778 hours per processed meeting |
| C_meeting | Average of recorded API costs | $0.06906 per processed meeting |

## Worked example

Use unrounded averages throughout. Round only the results displayed.

| Weekly amount per eligible organizer | Calculation | Expected USD |
|---|---|---:|
| Realized productivity benefit | 1 × 0.01 × T_h × 50 × 0.01 | $0.001091389 |
| API expense | 1 × 0.01 × 0.06906 | $0.000690600 |
| **Net value** | Benefit − expense | **$0.000400789** |

At 1% realization, the break-even hourly labor cost is C_meeting ÷ (T_h × R), or $31.64/hour. For positive adoption, changing adoption scales both sides equally.

## Scope

This model values recovered capacity and deducts only incremental API expense. It assumes existing infrastructure and maintenance costs stay unchanged. Human review is already included in assisted time. Decision support and avoided errors have no assigned dollar value. One tester evaluated synthetic meetings. These figures do not establish cash savings, a guaranteed minimum benefit or enterprise ROI.
