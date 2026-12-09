ALTER TABLE rework_steps ADD COLUMN job_id bigint;
ALTER TABLE rework_steps ADD COLUMN state_before text CHECK(state_before IN ('damp','loose','dry'));
ALTER TABLE rework_steps ADD COLUMN evidence_scope text CHECK(evidence_scope IN ('album','borrowed'));
ALTER TABLE rework_steps ADD COLUMN evidence_basis jsonb;
CREATE INDEX adhesive_cases_by_ref ON adhesive_cases(ref);
CREATE INDEX album_labels_by_album ON album_labels(album);
CREATE INDEX rework_steps_observed_by_case ON rework_steps(case_id) WHERE observed_state IS NOT NULL;
CREATE UNIQUE INDEX one_queued_route_job_per_case
    ON jobs ((payload->>'case_id')) WHERE status = 'queued' AND kind = 'route-residue';
