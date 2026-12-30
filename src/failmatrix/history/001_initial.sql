CREATE TABLE repositories (
    id INTEGER PRIMARY KEY,
    github_id INTEGER NOT NULL UNIQUE,
    slug TEXT NOT NULL COLLATE NOCASE,
    visibility TEXT NOT NULL CHECK (visibility IN ('public', 'private', 'internal'))
);

CREATE TABLE runs (
    id INTEGER PRIMARY KEY,
    repository_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    github_id INTEGER NOT NULL,
    workflow_id INTEGER,
    workflow_path TEXT,
    branch TEXT,
    event TEXT,
    created_at INTEGER,
    UNIQUE (repository_id, github_id)
);

CREATE TABLE attempts (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    number INTEGER NOT NULL CHECK (number > 0),
    head_sha TEXT,
    referenced_workflows TEXT,
    started_at INTEGER,
    status TEXT,
    conclusion TEXT,
    UNIQUE (run_id, number)
);

CREATE TABLE jobs (
    id INTEGER PRIMARY KEY,
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    github_id INTEGER NOT NULL,
    started_at INTEGER,
    name TEXT,
    configuration TEXT,
    status TEXT,
    conclusion TEXT,
    log_status TEXT NOT NULL,
    log_scope TEXT NOT NULL CHECK (log_scope IN ('job', 'failed_step')),
    evidence_rank INTEGER NOT NULL,
    UNIQUE (attempt_id, github_id)
);

CREATE TABLE occurrences (
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    fingerprint_version INTEGER NOT NULL CHECK (fingerprint_version > 0),
    fingerprint TEXT NOT NULL CHECK (length(fingerprint) = 64),
    category TEXT NOT NULL,
    PRIMARY KEY (job_id, fingerprint_version, fingerprint)
);

CREATE INDEX history_repository_slug ON repositories(slug);
CREATE INDEX history_job_date ON jobs(started_at);
CREATE INDEX history_category ON occurrences(category, job_id);
