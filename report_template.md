# Zippto Night Owl: report

## CFO memo

**Decision:** Do not keep night delivery as it is. (1) End the free-delivery waiver now. (2) Keep nights in Bengaluru and Mumbai with the Rs 25 fee. (3) In Gurugram and Hyderabad, test 2 night stores instead of 4 for 4 weeks, and close nights there if the test does not break even.

**Evidence**

1. Nights lose money. Contribution margin is -Rs 21.52 per night order against +Rs 97.17 per day order, about -Rs 6.3 lakh in 8 weeks. Hyderabad (-52.14) and Gurugram (-50.65) are far worse than Mumbai (-9.41) and Bengaluru (-1.77).
2. Free delivery does not pay for itself. It raised night orders per user by 14.9%, but did not clearly bring in more night users (+1.7%, p=0.38). Margin per user across all hours fell by Rs 14.16 (95% CI 7.93 to 20.39 lower).
3. The lift faded: +36.6% in launch week, -0.0% in week 16. There is also no sign of a day-time habit: day orders per user differ by +1.0% (p=0.28) between groups.

**What it should be worth** (estimate from the control group, weeks 13-16): with the fee restored, Bengaluru makes about +Rs 31,000 and Mumbai +Rs 7,000 per 4 weeks, while Gurugram loses about Rs 110,000 and Hyderabad Rs 101,000. Actual total for all four cities was about -Rs 326,000.

**Risks**

- Users who had free delivery may react worse to a new fee than the control group did. Watch weekly night orders.
- The 2-store test needs about 85-87% of demand to be kept just to break even. Longer rides may also raise rider cost and late deliveries.
- Only 8 weeks of night data. Seasonality cannot be measured.
- Growth's habit claim is not fully disproved: 85.7% of night customers ordered at night again. That shows repeat use, not extra day orders or profit.

---PAGEBREAK---

## The 12 answers

The same queries are in `sql/03_answers.sql`.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning | 316,981 |
| 2 | Net GMV since launch (Rs) | 1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV night / day (Rs) | 475.08 / 575.30 |
| 5 | On-time night / day | 80.31% / 66.58% |
| 6 | Margin per order night / day (Rs) | -21.52 / 97.17 |
| 7 | Worst city per night order | Hyderabad (-Rs 52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows in UTC | 102,224 |
| 12 | Night orders per user: free / control / lift | 0.7467 / 0.6501 / 14.85% |

## Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| Same order_id recorded twice (app and legacy_pos) | 3,702 extra rows | Keep one, preferring app. All business fields agree after conversion |
| UTC and IST mixed | 102,224 raw rows | Add 330 minutes to stamps ending in Z |
| Non-standard city spellings or spaces | 102,359 raw rows | Map to 4 cities |
| Test orders (C_TEST_QA, GMV Rs 1) | 917 raw, 900 after de-duplication | Remove |
| Refunds as negative rows (id ends -R), stamped 6 hours after the order | 10,128 raw, 10,005 after cleaning | Total per order; date by the original order |
| Cancelled orders | 8,661 after cleaning | Exclude |

Row counts: 340,249 raw; 336,547 after de-duplication; 335,647 after removing test orders; 316,981 delivered orders.

Check on the time-zone fix: after conversion there are no orders between 00:00 and 04:00 before the launch date.

## Unit economics

Margin = 22% x (GMV - discount) + delivery fee - rider cost by hour - Rs 7 packaging - night store cost. Night store cost is Rs 2,300 per night-enabled store per night, spread over that store-night's orders (16 stores x 56 nights, none empty).

{MARGIN_TABLE}

Break-even orders per store-night: 37.1 with the fee (control) and 61.7 with free delivery. The actual average is 32.7.

Refunds are not part of the cost sheet's revenue formula. If the goods margin on refunds is also lost, night margin is -24.36 (day 94.88). If the full refund is lost, -34.44 (day 86.76). The conclusion does not change.

## Experiment

Unit: customer. 42,000 assigned (21,098 free, 20,902 control), all kept, including those with no night order.

**Randomisation:** group sizes p=0.34, city mix p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53. Signup date differs at p=0.02. It is one marginal result among several checks and pre-launch behaviour is balanced, but it is a caveat.

{EXPERIMENT_TABLE}

95% intervals use unequal-variance standard errors; per-order metrics use the delta method because orders from one customer are related.

**Novelty effect** (night orders per user, lift by week): {NOVELTY}. The trend is -4.3 points per week (p=0.002). The 8-week average of 14.9% overstates the lasting effect.

**Could the result be wrong?** Both groups share stores, so extra free-delivery orders lower the store cost per order for control users too. Removing store cost altogether, margin per user is still Rs 7.47 lower with free delivery (95% CI 1.16 to 13.77). Many metrics were tested, so treat borderline p-values with care.

## Bonus: day orders and forecast

Night users ordered 3.45 day-time orders before launch and 3.44 after; others 3.40 and 3.44. This comparison is descriptive, because users chose whether to order at night. The randomised comparison above (+1.0%, p=0.28) is the stronger test.

The forecast is a straight-line trend per city on 8 weeks. It is rough, and its ranges ignore uncertainty in the trend itself.

{FORECAST}

## AI judgment

**Where AI helped:** Claude profiled the files, wrote the SQL, statistics, dashboard and the first draft of this report.

**How it was checked:** row counts reconciled at each cleaning step; duplicate pairs compared field by field; no pre-launch night orders after time conversion; refunds all match an original order and none exceeds its GMV; dashboard night figures match the SQL (29,343 orders, -21.52 margin).

**Where AI was wrong:** its first build script called a DuckDB method (`fetchone` on a relation) that the installed version no longer has, so the script crashed. Running it exposed this; `fetchall` fixed it. A later query also failed because the column `city` was ambiguous in a join.

## Queries

```
{SQL}
```
