-- Read-only view over aspect labels, so that complaint counts can be checked with the
-- same restricted account that runs the analytical queries. Additive and repeatable.
CREATE OR REPLACE VIEW ai_cross.review_aspects AS
SELECT review_id, aspect, sentiment, score, model_version
FROM public.fact_review_aspect;
REVOKE ALL ON ai_cross.review_aspects FROM PUBLIC;
GRANT SELECT ON ai_cross.review_aspects TO foody_ai_readonly;
