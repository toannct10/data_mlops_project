-- Same review set as PostgreSQL ai_cross.reviews, so checking queries give the same figures.
-- Public web reviews are kept in stg_reviews but are not part of that view.
select *
from {{ ref('stg_reviews') }}
where coalesce(source_dataset, '') <> 'foody_public_ordering_v1'
