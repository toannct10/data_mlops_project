-- Preserve every stored rating; allow genuinely comment-only operational feedback.
ALTER TABLE public_ordering_review ALTER COLUMN rating DROP NOT NULL;
