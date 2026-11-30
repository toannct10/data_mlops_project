-- One row per sales_month, restaurant_id.
select sales_month, restaurant_id, count(*) as row_count
from {{ ref('mart_monthly_sales') }}
group by sales_month, restaurant_id
having count(*) > 1
