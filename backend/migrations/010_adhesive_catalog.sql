CREATE TABLE album_labels(
    ref text PRIMARY KEY, album text NOT NULL, pocket integer NOT NULL CHECK(pocket BETWEEN 1 AND 500),
    face text NOT NULL, UNIQUE(album,pocket)
);
CREATE TABLE adhesive_trials(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    state_before text NOT NULL CHECK(state_before IN ('damp','loose','dry')),
    action text NOT NULL CHECK(action IN ('air','wait','set')),
    state_after text NOT NULL CHECK(state_after IN ('damp','loose','dry')),
    repetitions integer NOT NULL CHECK(repetitions BETWEEN 1 AND 300),
    UNIQUE(state_before,action,state_after)
);
