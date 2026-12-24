CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title       TEXT NOT NULL,
    insurer     TEXT,                       -- empty for a user's own upload
    category    TEXT NOT NULL CHECK (category IN ('health', 'term', 'other')),
    source_url  TEXT,                       -- official page of the PDF
    page_count  INT  NOT NULL,
    -- Both are empty for listed policies and both are set for private uploads.
    token_hash  TEXT,
    expires_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((token_hash IS NULL) = (expires_at IS NULL))
);

CREATE TABLE IF NOT EXISTS chunks (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id  UUID NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    position     INT  NOT NULL,             -- order inside the document
    page         INT  NOT NULL,
    heading      TEXT NOT NULL,
    text         TEXT NOT NULL,
    embedding    VECTOR(384) NOT NULL,
    UNIQUE (document_id, position)          -- also the index used to filter by document
);

-- The words of each chunk in their basic form ("surgeries" -> "surgeri"), for keyword search.
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS words TSVECTOR
    GENERATED ALWAYS AS (to_tsvector('english', heading || ' ' || text)) STORED;

-- The version of the policy, approved by the regulator, such as HDFHLIP25041V062425.
ALTER TABLE documents ADD COLUMN IF NOT EXISTS uin TEXT;

-- The PDFs of listed policies, kept here because many hosts empty their disk at every restart.
-- A visitor's own upload is never saved.
CREATE TABLE IF NOT EXISTS policy_files (
    document_id  UUID PRIMARY KEY REFERENCES documents (id) ON DELETE CASCADE,
    pdf          BYTEA NOT NULL
);

CREATE TABLE IF NOT EXISTS insurers (
    name      TEXT PRIMARY KEY,
    website   TEXT,
    helpline  TEXT,
    email     TEXT
);

CREATE TABLE IF NOT EXISTS users (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email          TEXT NOT NULL UNIQUE,     -- always lower case
    password_hash  TEXT NOT NULL,
    is_admin       BOOLEAN NOT NULL DEFAULT false,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash  TEXT PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at  TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS favourites (
    user_id      UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    document_id  UUID NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, document_id)
);

-- One counter per day and per person, network or action. Used for every limit.
CREATE TABLE IF NOT EXISTS usage (
    day    DATE NOT NULL DEFAULT current_date,
    key    TEXT NOT NULL,
    count  INT  NOT NULL,
    PRIMARY KEY (day, key)
);

-- Checked answers to common questions. Showing one uses no AI tokens.
CREATE TABLE IF NOT EXISTS ready_answers (
    document_id  UUID NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    question     TEXT NOT NULL,
    answer       JSONB NOT NULL,
    PRIMARY KEY (document_id, question)
);
