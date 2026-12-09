CREATE TABLE adhesive_cases(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ref text NOT NULL REFERENCES album_labels(ref),
    current_state text NOT NULL CHECK(current_state IN ('damp','loose','dry')),
    state text NOT NULL DEFAULT 'observing' CHECK(state IN ('observing','queued','routing','ready','filed')),
    operator_id bigint NOT NULL REFERENCES users(id),
    filed_by bigint REFERENCES users(id),
    last_minute integer NOT NULL CHECK(last_minute BETWEEN 0 AND 10080)
);
CREATE UNIQUE INDEX one_open_label_case ON adhesive_cases(ref) WHERE state <> 'filed';
