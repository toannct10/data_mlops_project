-- One row per order_date, restaurant_id.
select order_date, restaurant_id, count(*) as row_count
from {{ ref('mart_daily_sales') }}
group by order_date, restaurant_id
having count(*) > 1
