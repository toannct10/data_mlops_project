-- Additive operational demo feedback, deliberately separate from fact_review_v2.
-- Apply only after reviewing the pending review/cloud replay authorization.
CREATE TABLE IF NOT EXISTS public_ordering_review (
    review_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL UNIQUE REFERENCES fact_order(order_id),
    restaurant_id TEXT NOT NULL REFERENCES dim_sales_restaurant(restaurant_id),
    restaurant_name TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    customer_aspect_ratings JSONB NOT NULL CHECK (jsonb_typeof(customer_aspect_ratings)='object'),
    review_text TEXT NOT NULL CHECK (length(review_text)<=1000),
    created_at TIMESTAMPTZ NOT NULL,
    source_dataset TEXT NOT NULL CHECK (source_dataset='foody_public_ordering_v1'),
    payload_sha256 TEXT NOT NULL,
    event_id TEXT NOT NULL UNIQUE REFERENCES online_event_outbox(event_id)
        DEFERRABLE INITIALLY DEFERRED
);
