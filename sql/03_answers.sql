-- Q1: delivered orders after cleaning
SELECT COUNT(*) AS delivered_orders FROM fact;

-- Q2: net GMV by city since launch
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM fact WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3: night share of orders (%)
SELECT ROUND(100.0*AVG(is_night::INT),2) AS night_share_pct FROM fact WHERE since_launch;

-- Q4: average order value
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1;

-- Q5: on-time %
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time::INT),2) AS on_time_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1;

-- Q6: contribution margin per order, including cost of store-nights with no orders
SELECT CASE WHEN f.is_night THEN 'night' ELSE 'day' END AS period,
  ROUND((SUM(margin) - CASE WHEN f.is_night THEN (SELECT COALESCE(SUM(store_cost),0) FROM store_nights WHERE orders=0) ELSE 0 END)/COUNT(*),2) AS margin_per_order
FROM fact f WHERE since_launch GROUP BY f.is_night ORDER BY 1;

-- Q7: night margin per order by city (most negative first)
WITH o AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM fact WHERE since_launch AND is_night GROUP BY city),
     s AS (SELECT city, SUM(store_cost) c FROM store_nights GROUP BY city)
SELECT city, ROUND((m-c)/n,2) AS night_margin_per_order FROM o JOIN s USING (city) ORDER BY 2;

-- Q8: night repeat rate
SELECT ROUND(100.0*AVG((n>=2)::INT),2) AS repeat_rate_pct
FROM (SELECT customer_id, COUNT(*) n FROM fact WHERE since_launch AND is_night GROUP BY customer_id);

-- Q9: refund rate
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund)/SUM(gmv),2) AS refund_rate_pct FROM fact WHERE since_launch GROUP BY 1 ORDER BY 1;

-- Q10: duplicate rows removed
SELECT (SELECT COUNT(*) FROM typed) - (SELECT COUNT(*) FROM deduped) AS duplicate_rows_removed;

-- Q11: raw rows stamped in UTC
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12: night orders per assigned user (all assigned users, including zero-order users)
WITH g AS (
  SELECT e.experiment_group, COUNT(f.order_id)*1.0/COUNT(DISTINCT e.customer_id) AS per_user
  FROM experiment e LEFT JOIN fact f ON f.customer_id=e.customer_id AND f.is_night AND f.since_launch
  GROUP BY 1)
SELECT ROUND(MAX(per_user) FILTER (experiment_group='free_delivery'),4) AS free_delivery,
       ROUND(MAX(per_user) FILTER (experiment_group='control'),4) AS control,
       ROUND(100*(MAX(per_user) FILTER (experiment_group='free_delivery') / MAX(per_user) FILTER (experiment_group='control') - 1),2) AS lift_pct
FROM g;
