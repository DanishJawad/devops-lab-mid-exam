-- Runs once, when the data directory is empty (first start of a new volume).
CREATE TABLE IF NOT EXISTS notes (
    id         SERIAL PRIMARY KEY,
    body       TEXT        NOT NULL CHECK (length(body) BETWEEN 1 AND 500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO notes (body) VALUES
    ('docker compose up -d --build starts the frontend, backend and database'),
    ('kubectl get pods -n labnotes shows every pod Running'),
    ('git push runs the pipeline: build, test, push to Docker Hub, deploy');
