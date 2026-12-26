-- Load raw files (everything as text so messy values are not silently changed)
CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv('data/orders.csv', all_varchar=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/stores.csv');
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE experiment AS SELECT * FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv('data/customers.csv');

-- Fix types, city spellings and time zones
CREATE OR REPLACE TABLE typed AS
SELECT order_id, customer_id, store_id, rider_id, status, source_system,
  CASE lower(trim(city))
    WHEN 'mumbai' THEN 'Mumbai'       WHEN 'bombay' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurugram' THEN 'Gurugram'   WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  -- legacy_pos stamps are UTC (end in Z): add 5h30m. app stamps are already IST.
  CASE WHEN created_at LIKE '%Z'
       THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL '330 minutes'
       ELSE CAST(created_at AS TIMESTAMP) END AS created_ist,
  CAST(gmv AS DOUBLE) gmv, CAST(discount AS DOUBLE) discount, CAST(delivery_fee AS DOUBLE) delivery_fee,
  promo_code, CAST(promised_minutes AS INT) promised_minutes,
  TRY_CAST(delivered_minutes AS DOUBLE) delivered_minutes,
  lower(is_test)='true' AS is_test
FROM raw_orders;

-- Remove duplicates: the same order_id was recorded by both systems. Keep one row, preferring the app (IST) row.
CREATE OR REPLACE TABLE deduped AS
SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

CREATE OR REPLACE TABLE no_test AS SELECT * FROM deduped WHERE NOT is_test;

-- Refunds are negative rows with id '<order_id>-R': total them per original order
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -SUM(gmv) AS refund
FROM no_test WHERE status='REFUNDED' GROUP BY 1;
