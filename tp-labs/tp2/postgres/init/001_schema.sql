CREATE SCHEMA IF NOT EXISTS course_lab;
-- Empty table scaffold; exact official CSV columns must be checked before import.
CREATE TABLE IF NOT EXISTS course_lab.order_detail (
  order_id BIGINT,
  product_id BIGINT,
  quantity INTEGER,
  unit_price NUMERIC(12,2)
);
