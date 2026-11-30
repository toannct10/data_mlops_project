-- One row per analysis_month, restaurant_id.
select analysis_month, restaurant_id, count(*) as row_count
from {{ ref('mart_cross_analysis') }}
group by analysis_month, restaurant_id
having count(*) > 1
