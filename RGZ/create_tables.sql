BEGIN;
CREATE TABLE IF NOT EXISTS applications (
    id UUID PRIMARY KEY,
    number VARCHAR(40) NOT NULL UNIQUE,
    status VARCHAR(30) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now(),
    full_name VARCHAR(200) NOT NULL,
    email VARCHAR(200) NOT NULL,
    program VARCHAR(150) NOT NULL,
    exam_score INTEGER NOT NULL,
    documents_complete BOOLEAN NOT NULL,
    consent BOOLEAN NOT NULL,
    documents_result BOOLEAN,
    scores_result BOOLEAN,
    CONSTRAINT ck_application_status CHECK (status IN ('draft','submitted','revision','checking','commission','admitted','rejected','cancelled','expired')),
    CONSTRAINT ck_exam_score CHECK (exam_score BETWEEN 0 AND 300)
);
CREATE INDEX IF NOT EXISTS ix_applications_status ON applications(status);
CREATE INDEX IF NOT EXISTS ix_applications_program ON applications(program);
CREATE TABLE IF NOT EXISTS application_history (
    id SERIAL PRIMARY KEY,
    application_id UUID NOT NULL REFERENCES applications(id),
    action VARCHAR(40) NOT NULL,
    from_status VARCHAR(30),
    to_status VARCHAR(30) NOT NULL,
    actor_role VARCHAR(30) NOT NULL,
    actor VARCHAR(200) NOT NULL,
    comment TEXT,
    occurred_at TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_application_history_application_id ON application_history(application_id);
COMMIT;
