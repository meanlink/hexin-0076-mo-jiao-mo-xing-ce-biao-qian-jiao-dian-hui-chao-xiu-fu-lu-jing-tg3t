CREATE TABLE rework_steps(
    case_id bigint NOT NULL REFERENCES adhesive_cases(id),
    step smallint NOT NULL CHECK(step BETWEEN 1 AND 12),
    issued_action text NOT NULL CHECK(issued_action IN ('air','wait','set')),
    recommended_state text NOT NULL CHECK(recommended_state IN ('damp','loose','dry')),
    success_estimate double precision NOT NULL CHECK(success_estimate BETWEEN 0 AND 1),
    earliest_minute integer NOT NULL CHECK(earliest_minute BETWEEN 0 AND 10160),
    observed_state text CHECK(observed_state IN ('damp','loose','dry')),
    observed_minute integer CHECK(observed_minute BETWEEN 0 AND 10080),
    PRIMARY KEY(case_id,step),
    CHECK((observed_state IS NULL)=(observed_minute IS NULL))
);
