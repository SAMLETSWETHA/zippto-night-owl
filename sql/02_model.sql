-- One row per delivered order. Night, hour and week always use the ORDER time in IST.
CREATE OR REPLACE TABLE base AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.created_ist,
  CAST(o.created_ist AS DATE) AS order_date,
  hour(o.created_ist) AS hr,
  hour(o.created_ist) < 4 AS is_night,
  o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
  date_diff('day', DATE '2026-08-03', CAST(o.created_ist AS DATE)) // 7 + 1 AS week,
  e.experiment_group,
  o.gmv, o.discount, o.delivery_fee, COALESCE(r.refund,0) AS refund,
  o.delivered_minutes <= o.promised_minutes AS on_time,
  0.22*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost,
  7.0 AS packaging_cost
FROM no_test o
LEFT JOIN refunds r USING (order_id)
LEFT JOIN experiment e USING (customer_id)
JOIN rider_cost c ON c.hour = hour(o.created_ist)
WHERE o.status='DELIVERED';

-- Every night-enabled store, every night since launch (also nights with zero orders)
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d.night_date, 2300.0 AS store_cost, COUNT(b.order_id) AS orders
FROM stores s
CROSS JOIN (SELECT CAST(range AS DATE) night_date
            FROM range(DATE '2026-09-28', DATE '2026-11-23', INTERVAL 1 DAY)) d
LEFT JOIN base b ON b.store_id=s.store_id AND b.order_date=d.night_date AND b.is_night AND b.since_launch
WHERE s.night_enabled
GROUP BY ALL;

-- Spread each store-night cost over its orders
CREATE OR REPLACE TABLE fact AS
SELECT b.*,
  COALESCE(n.store_cost / n.orders, 0) AS store_cost,
  b.net_revenue - b.rider_cost - b.packaging_cost - COALESCE(n.store_cost / n.orders, 0) AS margin
FROM base b
LEFT JOIN store_nights n
  ON b.is_night AND b.since_launch AND n.store_id=b.store_id AND n.night_date=b.order_date;
