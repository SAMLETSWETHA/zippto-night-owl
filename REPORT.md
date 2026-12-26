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

| # | Question | Answer | Query |
|---|---|---|---|
| 1 | Delivered orders after cleaning | 316,981 | SELECT COUNT(*) AS delivered_orders FROM fact |
| 2 | Net GMV since launch (Rs) | 1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52 | SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM fact WHERE since_launch GROUP BY city ORDER BY net_gmv DESC |
| 3 | Night share of orders | 16.89% | SELECT ROUND(100.0*AVG(is_night::INT),2) AS night_share_pct FROM fact WHERE since_launch |
| 4 | AOV night / day (Rs) | 475.08 / 575.30 | SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 |
| 5 | On-time night / day | 80.31% / 66.58% | SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time::INT),2) AS on_time_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 |
| 6 | Margin per order night / day (Rs) | -21.52 / 97.17 | SELECT CASE WHEN f.is_night THEN 'night' ELSE 'day' END AS period, ROUND((SUM(margin) - CASE WHEN f.is_night THEN (SELECT COALESCE(SUM(store_cost),0) FROM store_nights WHERE orders=0) ELSE 0 END)/COUNT(*),2) AS margin_per_order FROM fact f WHERE since_launch GROUP BY f.is_night ORDER BY 1 |
| 7 | Worst city per night order | Hyderabad (-Rs 52.14) | WITH o AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM fact WHERE since_launch AND is_night GROUP BY city), s AS (SELECT city, SUM(store_cost) c FROM store_nights GROUP BY city) SELECT city, ROUND((m-c)/n,2) AS night_margin_per_order FROM o JOIN s USING (city) ORDER BY 2 |
| 8 | Night repeat rate | 85.72% | SELECT ROUND(100.0*AVG((n>=2)::INT),2) AS repeat_rate_pct FROM (SELECT customer_id, COUNT(*) n FROM fact WHERE since_launch AND is_night GROUP BY customer_id) |
| 9 | Refund rate night / day | 2.72% / 1.81% | SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund)/SUM(gmv),2) AS refund_rate_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1 |
| 10 | Duplicate rows removed | 3,702 | SELECT (SELECT COUNT(*) FROM typed) - (SELECT COUNT(*) FROM deduped) AS duplicate_rows_removed |
| 11 | Raw rows in UTC | 102,224 | SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z' |
| 12 | Night orders per user: free / control / lift | 0.7467 / 0.6501 / 14.85% | WITH g AS ( SELECT e.experiment_group, COUNT(f.order_id)*1.0/COUNT(DISTINCT e.customer_id) AS per_user FROM experiment e LEFT JOIN fact f ON f.customer_id=e.customer_id AND f.is_night AND f.since_launch GROUP BY 1) SELECT ROUND(MAX(per_user) FILTER (experiment_group='free_delivery'),4) AS free_delivery, ROUND(MAX(per_user) FILTER (experiment_group='control'),4) AS control, ROUND(100*(MAX(per_user) FILTER (experiment_group='free_delivery') / MAX(per_user) FILTER (experiment_group='control') - 1),2) AS lift_pct FROM g |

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

| city | hour_band | orders | aov | net_revenue | rider | packaging | store | margin |
|---|---|---|---|---|---|---|---|---|
| Bengaluru | 00-04 | 10070 | 477.32 | 114.39 | 58.0 | 7.0 | 51.16 | -1.77 |
| Bengaluru | 04-08 | 1432 | 588.09 | 141.88 | 34.0 | 7.0 | 0.0 | 100.88 |
| Bengaluru | 08-12 | 8835 | 571.19 | 138.19 | 34.0 | 7.0 | 0.0 | 97.19 |
| Bengaluru | 12-16 | 10203 | 583.43 | 140.62 | 34.0 | 7.0 | 0.0 | 99.62 |
| Bengaluru | 16-20 | 14848 | 570.18 | 137.97 | 34.0 | 7.0 | 0.0 | 96.97 |
| Bengaluru | 20-24 | 13361 | 572.92 | 138.41 | 36.97 | 7.0 | 0.0 | 94.44 |
| Gurugram | 00-04 | 5239 | 471.39 | 112.68 | 58.0 | 7.0 | 98.34 | -50.65 |
| Gurugram | 04-08 | 789 | 566.05 | 136.82 | 34.0 | 7.0 | 0.0 | 95.82 |
| Gurugram | 08-12 | 4624 | 577.69 | 139.52 | 34.0 | 7.0 | 0.0 | 98.52 |
| Gurugram | 12-16 | 5479 | 579.77 | 139.96 | 34.0 | 7.0 | 0.0 | 98.96 |
| Gurugram | 16-20 | 7915 | 577.15 | 139.29 | 34.0 | 7.0 | 0.0 | 98.29 |
| Gurugram | 20-24 | 6963 | 577.26 | 139.43 | 37.0 | 7.0 | 0.0 | 95.43 |
| Hyderabad | 00-04 | 5061 | 478.21 | 114.65 | 58.0 | 7.0 | 101.8 | -52.14 |
| Hyderabad | 04-08 | 768 | 583.84 | 140.9 | 34.0 | 7.0 | 0.0 | 99.9 |
| Hyderabad | 08-12 | 4755 | 568.55 | 137.47 | 34.0 | 7.0 | 0.0 | 96.47 |
| Hyderabad | 12-16 | 5435 | 575.25 | 139.05 | 34.0 | 7.0 | 0.0 | 98.05 |
| Hyderabad | 16-20 | 7749 | 575.16 | 138.89 | 34.0 | 7.0 | 0.0 | 97.89 |
| Hyderabad | 20-24 | 6874 | 578.63 | 139.7 | 36.97 | 7.0 | 0.0 | 95.72 |
| Mumbai | 00-04 | 8973 | 472.94 | 113.01 | 58.0 | 7.0 | 57.42 | -9.41 |
| Mumbai | 04-08 | 1340 | 568.59 | 137.56 | 34.0 | 7.0 | 0.0 | 96.56 |
| Mumbai | 08-12 | 8002 | 574.57 | 138.8 | 34.0 | 7.0 | 0.0 | 97.8 |
| Mumbai | 12-16 | 9387 | 577.48 | 139.52 | 34.0 | 7.0 | 0.0 | 98.52 |
| Mumbai | 16-20 | 13445 | 572.14 | 138.32 | 34.0 | 7.0 | 0.0 | 97.32 |
| Mumbai | 20-24 | 12179 | 577.52 | 139.5 | 36.98 | 7.0 | 0.0 | 95.52 |

Break-even orders per store-night: 37.1 with the fee (control) and 61.7 with free delivery. The actual average is 32.7.

Refunds are not part of the cost sheet's revenue formula. If the goods margin on refunds is also lost, night margin is -24.36 (day 94.88). If the full refund is lost, -34.44 (day 86.76). The conclusion does not change.

## Experiment

Unit: customer. 42,000 assigned (21,098 free, 20,902 control), all kept, including those with no night order.

**Randomisation:** group sizes p=0.34, city mix p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53. Signup date differs at p=0.02. It is one marginal result among several checks and pre-launch behaviour is balanced, but it is a caveat.

| Metric | Free | Control | Difference | 95% CI | p |
|---|---|---|---|---|---|
| Night conversion (share of users) | 0.215 | 0.212 | 0.004 | -0.004 to 0.011 | 0.377 |
| Night orders per user | 0.747 | 0.65 | 0.097 | 0.067 to 0.126 | <0.001 |
| Night AOV (Rs) | 475.536 | 474.543 | 0.993 | -4.207 to 6.193 | 0.708 |
| Night margin per order (Rs) | -32.914 | -8.315 | -24.599 | -26.169 to -23.028 | <0.001 |
| Night margin per user (Rs) | -24.577 | -5.406 | -19.171 | -20.500 to -17.842 | <0.001 |
| Day orders per user | 3.454 | 3.421 | 0.033 | -0.026 to 0.091 | 0.275 |
| All orders per user | 4.201 | 4.071 | 0.129 | 0.064 to 0.195 | <0.001 |
| All-hours margin per user (Rs) | 311.973 | 326.131 | -14.159 | -20.388 to -7.929 | <0.001 |
| All-hours margin per user, before store cost (Rs) | 364.371 | 371.836 | -7.465 | -13.772 to -1.158 | 0.020 |

95% intervals use unequal-variance standard errors; per-order metrics use the delta method because orders from one customer are related.

**Novelty effect** (night orders per user, lift by week): week 9: 36.6%, week 10: 27.2%, week 11: 12.0%, week 12: 14.4%, week 13: 10.2%, week 14: 12.5%, week 15: 7.5%, week 16: -0.0%. The trend is -4.3 points per week (p=0.002). The 8-week average of 14.9% overstates the lasting effect.

**Could the result be wrong?** Both groups share stores, so extra free-delivery orders lower the store cost per order for control users too. Removing store cost altogether, margin per user is still Rs 7.47 lower with free delivery (95% CI 1.16 to 13.77). Many metrics were tested, so treat borderline p-values with care.

## Bonus: day orders and forecast

Night users ordered 3.45 day-time orders before launch and 3.44 after; others 3.40 and 3.44. This comparison is descriptive, because users chose whether to order at night. The randomised comparison above (+1.0%, p=0.28) is the stronger test.

The forecast is a straight-line trend per city on 8 weeks. It is rough, and its ranges ignore uncertainty in the trend itself.

| week | Bengaluru | Gurugram | Hyderabad | Mumbai |
|---|---|---|---|---|
| 17 | 1148 | 633 | 580 | 1075 |
| 18 | 1123 | 628 | 568 | 1065 |
| 19 | 1098 | 623 | 556 | 1055 |
| 20 | 1073 | 619 | 544 | 1045 |

## AI judgment

**Where AI helped:** Claude profiled the files, wrote the SQL, statistics, dashboard and the first draft of this report.

**How it was checked:** row counts reconciled at each cleaning step; duplicate pairs compared field by field; no pre-launch night orders after time conversion; refunds all match an original order and none exceeds its GMV; dashboard night figures match the SQL (29,343 orders, -21.52 margin).

**Where AI was wrong:** its first build script called a DuckDB method (`fetchone` on a relation) that the installed version no longer has, so the script crashed. Running it exposed this; `fetchall` fixed it. A later query also failed because the column `city` was ambiguous in a join.

