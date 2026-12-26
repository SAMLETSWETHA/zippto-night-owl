"""M2 break-down, break-even, sensitivity and a 'restore the fee' what-if."""
import duckdb
q = duckdb.sql
q("CREATE VIEW fact AS SELECT * FROM 'data/fact.parquet'")
q("CREATE VIEW sn AS SELECT * FROM 'data/store_nights.parquet'")
def show(name, sql):
    df = q(sql).df(); df.to_csv(f"results/{name}.csv", index=False); print(name); print(df.to_string(index=False))

show("margin_hour_city", """SELECT city,
 CASE WHEN hr<4 THEN '00-04' WHEN hr<8 THEN '04-08' WHEN hr<12 THEN '08-12' WHEN hr<16 THEN '12-16' WHEN hr<20 THEN '16-20' ELSE '20-24' END AS hour_band,
 COUNT(*) orders, ROUND(AVG(gmv),2) aov, ROUND(AVG(net_revenue),2) net_revenue, ROUND(AVG(rider_cost),2) rider,
 7.0 packaging, ROUND(AVG(store_cost),2) store, ROUND(AVG(margin),2) margin
 FROM fact WHERE since_launch GROUP BY ALL ORDER BY ALL""")

show("breakeven", """SELECT experiment_group, ROUND(AVG(net_revenue-rider_cost-packaging_cost),2) before_store,
 ROUND(2300/AVG(net_revenue-rider_cost-packaging_cost),1) breakeven_orders_per_store_night,
 (SELECT ROUND(AVG(orders),1) FROM sn) actual_orders_per_store_night
 FROM fact WHERE since_launch AND is_night GROUP BY 1 ORDER BY 1""")

# What if every user behaved like the control group? Uses the last 4 weeks, after novelty wore off.
for name, start in [("fee_restored_all8", 9), ("fee_restored_last4", 13)]:
    show(name, f"""WITH users AS (SELECT experiment_group g, COUNT(*) n FROM 'data/experiment.parquet' GROUP BY 1),
 c AS (SELECT city, COUNT(*) orders, SUM(net_revenue-rider_cost-packaging_cost) m FROM fact
       WHERE is_night AND since_launch AND week>={start} AND experiment_group='control' GROUP BY 1),
 s AS (SELECT city, SUM(store_cost) cost FROM sn WHERE night_date >= DATE '2026-08-03' + ({start}-1)*7 GROUP BY 1),
 k AS (SELECT SUM(n)*1.0/MAX(n) FILTER (g='control') AS scale FROM users)
 SELECT c.city, ROUND(orders*scale) est_orders, ROUND((m*scale-cost)/(orders*scale),2) est_margin_per_order,
   ROUND(m*scale-cost) est_total_margin FROM c,s,k WHERE c.city=s.city ORDER BY 1""")

show("actual_last4", """WITH c AS (SELECT city, COUNT(*) orders, SUM(net_revenue-rider_cost-packaging_cost) m FROM fact WHERE is_night AND week>=13 GROUP BY 1),
 s AS (SELECT city, SUM(store_cost) cost FROM sn WHERE night_date>=DATE '2026-10-26' GROUP BY 1)
 SELECT city, ROUND((m-cost)/orders,2) margin_per_order, ROUND(m-cost) total_margin FROM c JOIN s USING(city) ORDER BY 1""")

show("sensitivity", """SELECT is_night, ROUND(AVG(margin),2) as_cost_sheet,
 ROUND(AVG(margin-0.22*refund),2) lose_margin_on_refunds, ROUND(AVG(margin-refund),2) lose_full_refund
 FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1""")
