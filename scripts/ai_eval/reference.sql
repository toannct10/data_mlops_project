-- Independent reference answers for the 50 AI questions, written against the base
-- tables (not the application's views or Python). Run with psql -f; output is
-- "key|json" per line. Cross scope: reviews and orders from :start to :today.
\set ON_ERROR_STOP on
\pset tuples_only on
\pset format unaligned
\pset fieldsep '|'
\set start '2025-01-01'
\set today '2026-11-30'

CREATE TEMP VIEW o AS
SELECT f.order_id, f.restaurant_id, r.restaurant_name, d.calendar_date AS day,
       to_char(d.calendar_date, 'YYYY-MM') AS month, upper(f.order_status) AS status,
       f.total_amount AS amount
FROM fact_order f JOIN dim_date d USING (date_key)
JOIN dim_sales_restaurant r USING (restaurant_id);

CREATE TEMP VIEW v AS
SELECT f.review_id, f.restaurant_id, r.restaurant_name, d.calendar_date AS day,
       to_char(d.calendar_date, 'YYYY-MM') AS month, f.source, f.review_text, f.created_at,
       f.review_timestamp,
       f.rating * CASE WHEN f.source = 'live_web' THEN 2 ELSE 1 END AS rating10,
       upper(coalesce(f.overall_sentiment, f.predicted_sentiment)) AS sentiment,
       (f.absa_model_version IS NOT NULL AND f.relevance_label IS DISTINCT FROM 'NOT_RELEVANT'
        AND upper(coalesce(f.overall_sentiment, f.predicted_sentiment))
            IN ('POSITIVE', 'NEUTRAL', 'NEGATIVE')) AS valid
FROM fact_review_v2 f JOIN dim_date d USING (date_key)
JOIN dim_sales_restaurant r USING (restaurant_id)
WHERE d.calendar_date BETWEEN :'start' AND :'today';

-- Sales aggregates, all stored records (the Sales module's scope) ------------------
CREATE TEMP VIEW by_restaurant AS
SELECT restaurant_id, restaurant_name, count(*) AS orders,
       count(*) FILTER (WHERE status = 'DELIVERED') AS delivered,
       count(*) FILTER (WHERE status = 'CANCELLED') AS cancelled,
       coalesce(sum(amount) FILTER (WHERE status = 'DELIVERED'), 0) AS revenue,
       sum(amount) AS nominal
FROM o GROUP BY 1, 2;
CREATE TEMP VIEW by_month AS
SELECT scope, month, count(*) AS orders,
       count(*) FILTER (WHERE status = 'DELIVERED') AS delivered,
       count(*) FILTER (WHERE status = 'CANCELLED') AS cancelled,
       coalesce(sum(amount) FILTER (WHERE status = 'DELIVERED'), 0) AS revenue,
       sum(amount) AS nominal,
       round(100.0 * count(*) FILTER (WHERE status = 'CANCELLED') / count(*), 2) AS cancel_rate,
       round(sum(amount) FILTER (WHERE status = 'DELIVERED')
             / nullif(count(*) FILTER (WHERE status = 'DELIVERED'), 0)) AS aov
FROM (SELECT 'all' AS scope, * FROM o UNION ALL
      SELECT restaurant_id, * FROM o WHERE restaurant_id IN ('145', '2642', '1803')) s
GROUP BY 1, 2;

SELECT 'totals_all', row_to_json(t) FROM (SELECT count(*) orders,
  count(*) FILTER (WHERE status='DELIVERED') delivered,
  sum(amount) FILTER (WHERE status='DELIVERED') revenue, max(day) last_day FROM o) t;
SELECT 'totals_to_today', row_to_json(t) FROM (SELECT count(*) orders,
  count(*) FILTER (WHERE status='DELIVERED') delivered,
  sum(amount) FILTER (WHERE status='DELIVERED') revenue FROM o WHERE day <= :'today') t;
SELECT 'totals_145', row_to_json(t) FROM by_restaurant t WHERE restaurant_id='145';
SELECT 'month_max_' || scope, json_agg(row_to_json(m)) FROM by_month m
  WHERE revenue = (SELECT max(revenue) FROM by_month x WHERE x.scope = m.scope) GROUP BY scope;
SELECT 'month_min_' || scope, json_agg(row_to_json(m)) FROM by_month m
  WHERE revenue = (SELECT min(revenue) FROM by_month x WHERE x.scope = m.scope) GROUP BY scope;
SELECT 'month_most_delivered_' || scope, json_agg(row_to_json(m)) FROM by_month m
  WHERE delivered = (SELECT max(delivered) FROM by_month x WHERE x.scope = m.scope) GROUP BY scope;
SELECT 'month_cancel_max_100_' || scope, json_agg(row_to_json(m)) FROM by_month m
  WHERE orders >= 100 AND cancel_rate = (SELECT max(cancel_rate) FROM by_month x
        WHERE x.scope = m.scope AND x.orders >= 100) GROUP BY scope;
SELECT 'top5_revenue', json_agg(row_to_json(t)) FROM (SELECT *, round(100.0*cancelled/orders,2) cancel_rate
  FROM by_restaurant ORDER BY revenue DESC LIMIT 5) t;
SELECT 'r2642', row_to_json(t) FROM by_restaurant t WHERE restaurant_id='2642';
SELECT 'm_' || scope || '_' || month, row_to_json(m) FROM by_month m
  WHERE month IN ('2025-12','2026-04','2026-05','2026-06') ORDER BY 1;
SELECT 'growth_abs', json_agg(row_to_json(t)) FROM (
  SELECT restaurant_id, max(restaurant_name) restaurant_name,
    sum(amount) FILTER (WHERE month='2026-05' AND status='DELIVERED') may,
    sum(amount) FILTER (WHERE month='2026-06' AND status='DELIVERED') june,
    sum(amount) FILTER (WHERE month='2026-06' AND status='DELIVERED')
      - sum(amount) FILTER (WHERE month='2026-05' AND status='DELIVERED') diff
  FROM o GROUP BY 1 HAVING count(*) FILTER (WHERE month='2026-05' AND status='DELIVERED') > 0
    AND count(*) FILTER (WHERE month='2026-06' AND status='DELIVERED') > 0
  ORDER BY diff DESC LIMIT 3) t;
SELECT 'many_orders_low_aov_thresholds', row_to_json(t) FROM (SELECT
  percentile_cont(0.5) WITHIN GROUP (ORDER BY orders) median_orders,
  percentile_cont(0.5) WITHIN GROUP (ORDER BY revenue/nullif(delivered,0)) median_aov FROM by_restaurant) t;
SELECT 'restaurants_orders_aov', json_object_agg(restaurant_id, json_build_array(orders, round(revenue/nullif(delivered,0))))
  FROM by_restaurant WHERE orders >= 130;
SELECT 'top3_share', row_to_json(t) FROM (SELECT sum(revenue) top3,
  (SELECT sum(revenue) FROM by_restaurant) total,
  round(100.0*sum(revenue)/(SELECT sum(revenue) FROM by_restaurant),4) share
  FROM (SELECT revenue FROM by_restaurant ORDER BY revenue DESC LIMIT 3) x) t;

-- Cross scope: start..today -------------------------------------------------------
CREATE TEMP VIEW oc AS SELECT * FROM o WHERE day BETWEEN :'start' AND :'today';
CREATE TEMP VIEW rv AS
SELECT restaurant_id, max(restaurant_name) restaurant_name, count(*) reviews,
  count(*) FILTER (WHERE valid) eligible,
  count(*) FILTER (WHERE valid AND sentiment='NEGATIVE') negative,
  count(*) FILTER (WHERE valid AND sentiment='POSITIVE') positive,
  round(avg(rating10), 2) rating10 FROM v GROUP BY 1;
CREATE TEMP VIEW mv AS
SELECT scope, month, count(*) reviews, count(*) FILTER (WHERE valid) eligible,
  count(*) FILTER (WHERE valid AND sentiment='NEGATIVE') negative,
  count(*) FILTER (WHERE valid AND sentiment='POSITIVE') positive
FROM (SELECT 'all' scope, * FROM v UNION ALL
      SELECT restaurant_id, * FROM v WHERE restaurant_id IN ('145','2642','1803')) s GROUP BY 1, 2;
CREATE TEMP VIEW mr AS
SELECT scope, month, coalesce(sum(amount) FILTER (WHERE status='DELIVERED'),0) revenue FROM (
  SELECT 'all' scope, * FROM oc UNION ALL
  SELECT restaurant_id, * FROM oc WHERE restaurant_id IN ('145','2642','1803')) s GROUP BY 1, 2;

SELECT 'neg_month_' || scope, json_agg(json_build_object('month', month, 'negative', negative,
    'revenue', (SELECT revenue FROM mr WHERE mr.scope=m.scope AND mr.month=m.month)))
  FROM mv m WHERE negative = (SELECT max(negative) FROM mv x WHERE x.scope=m.scope) GROUP BY scope;
SELECT 'neg_restaurants', json_agg(row_to_json(t)) FROM (SELECT * FROM rv ORDER BY negative DESC LIMIT 5) t;
SELECT 'most_reviews', json_agg(row_to_json(t)) FROM (SELECT * FROM rv ORDER BY reviews DESC LIMIT 3) t;
SELECT 'june_positive_' || scope, row_to_json(m) FROM mv m WHERE month='2026-06';
SELECT 'rv_' || restaurant_id, row_to_json(rv) FROM rv WHERE restaurant_id IN ('145','2642','1803');
SELECT 'latest_review', row_to_json(t) FROM (SELECT review_id, restaurant_id, restaurant_name,
  day, review_timestamp, review_text FROM v ORDER BY coalesce(review_timestamp, created_at, day::timestamp) DESC LIMIT 2) t LIMIT 2;
SELECT 'neg_aspects_' || scope, json_agg(json_build_array(aspect, n) ORDER BY n DESC) FROM (
  SELECT scope, aspect, count(DISTINCT review_id) n FROM (
    SELECT 'all' scope, v.review_id, a.aspect FROM v JOIN fact_review_aspect a USING (review_id)
      WHERE lower(a.sentiment)='negative' AND v.valid
    UNION ALL SELECT v.restaurant_id, v.review_id, a.aspect FROM v JOIN fact_review_aspect a USING (review_id)
      WHERE lower(a.sentiment)='negative' AND v.valid AND v.restaurant_id IN ('145','2642','1803')) s
  GROUP BY 1, 2) g GROUP BY scope;
SELECT 'top_revenue_month_of_worst', json_agg(row_to_json(t)) FROM (
  SELECT restaurant_id, max(restaurant_name) restaurant_name, sum(amount) revenue FROM oc
  WHERE status='DELIVERED' AND month = (SELECT month FROM mv WHERE scope='all' ORDER BY negative DESC LIMIT 1)
  GROUP BY 1 ORDER BY revenue DESC LIMIT 3) t;
SELECT 'june_2642_negative', json_agg(json_build_object('id', review_id, 'text', left(review_text, 160)))
  FROM v WHERE restaurant_id='2642' AND month='2026-06' AND valid AND sentiment='NEGATIVE';
SELECT 'revenue_to_today', json_agg(row_to_json(t)) FROM (SELECT restaurant_id,
  sum(amount) FILTER (WHERE status='DELIVERED') revenue FROM oc GROUP BY 1 ORDER BY revenue DESC NULLS LAST LIMIT 5) t;
SELECT 'price_aspects_145', json_object_agg(sentiment, n) FROM (SELECT lower(a.sentiment) sentiment,
  count(DISTINCT review_id) n FROM v JOIN fact_review_aspect a USING (review_id)
  WHERE v.restaurant_id='145' AND v.valid AND a.aspect LIKE '%PRICE%' GROUP BY 1) t;
SELECT 'down_revenue_up_negative_' || scope, json_agg(row_to_json(t) ORDER BY month) FROM (
  SELECT scope, month, revenue, prev_revenue, negative, prev_negative FROM (
    SELECT r.scope, r.month, r.revenue, lag(r.revenue) OVER w prev_revenue,
      coalesce(m.negative,0) negative, lag(coalesce(m.negative,0)) OVER w prev_negative
    FROM mr r LEFT JOIN mv m USING (scope, month) WINDOW w AS (PARTITION BY r.scope ORDER BY r.month)) x
  WHERE revenue < prev_revenue AND negative > prev_negative) t GROUP BY scope;
SELECT 'high_rating_service_complaints', json_agg(row_to_json(t)) FROM (
  SELECT rv.restaurant_id, rv.restaurant_name, rv.rating10, rv.reviews, count(DISTINCT v.review_id) service_negative
  FROM rv JOIN v USING (restaurant_id) JOIN fact_review_aspect a USING (review_id)
  WHERE a.aspect LIKE 'SERVICE%' AND lower(a.sentiment)='negative' AND v.valid
    AND rv.rating10 >= (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY rating10) FROM rv)
  GROUP BY 1,2,3,4 ORDER BY service_negative DESC LIMIT 5) t;
SELECT 'may_june_up_and_negative_up', json_agg(restaurant_id ORDER BY restaurant_id) FROM (
  SELECT restaurant_id FROM (
    SELECT restaurant_id, sum(amount) FILTER (WHERE month='2026-05' AND status='DELIVERED') a,
      sum(amount) FILTER (WHERE month='2026-06' AND status='DELIVERED') b FROM o GROUP BY 1) s
  JOIN (SELECT restaurant_id,
      count(*) FILTER (WHERE month='2026-05' AND valid AND sentiment='NEGATIVE')::numeric
        / nullif(count(*) FILTER (WHERE month='2026-05' AND valid),0) n5,
      count(*) FILTER (WHERE month='2026-06' AND valid AND sentiment='NEGATIVE')::numeric
        / nullif(count(*) FILTER (WHERE month='2026-06' AND valid),0) n6 FROM v GROUP BY 1) n USING (restaurant_id)
  WHERE b > a AND n6 > n5) t;
