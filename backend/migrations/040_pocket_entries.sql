CREATE TABLE pocket_entries(
    case_id bigint PRIMARY KEY REFERENCES adhesive_cases(id),
    album text NOT NULL,
    pocket integer NOT NULL,
    archive_ticket text NOT NULL UNIQUE,
    clerk bigint NOT NULL REFERENCES users(id)
);
