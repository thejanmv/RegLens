CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    id           text PRIMARY KEY,
    doc_id       text NOT NULL,
    doc_title    text NOT NULL,
    version      text NOT NULL,
    source_url   text NOT NULL,
    clause       text NOT NULL,
    heading      text NOT NULL DEFAULT '',
    page         int,
    access_level text NOT NULL CHECK (access_level IN ('public', 'internal')),
    content      text NOT NULL,
    embedding    vector(384) NOT NULL,
    tsv          tsvector GENERATED ALWAYS AS (
        to_tsvector('english', doc_title || ' ' || heading || ' ' || content)
    ) STORED
);

CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_doc_idx ON chunks (doc_id);
-- No vector index: a few hundred rows scan exactly in milliseconds.
