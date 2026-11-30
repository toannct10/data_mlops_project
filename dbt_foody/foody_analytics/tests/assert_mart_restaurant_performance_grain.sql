-- One row per restaurant_id.
select restaurant_id, count(*) as row_count
from {{ ref('mart_restaurant_performance') }}
group by restaurant_id
having count(*) > 1
