-- Runs once, when the data directory is empty (first start of a new volume).
CREATE TABLE IF NOT EXISTS notes (
    id         SERIAL PRIMARY KEY,
    body       TEXT        NOT NULL CHECK (length(body) BETWEEN 1 AND 500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO notes (body) VALUES
    ('Mid-term: deployed on EC2 behind an ALB and Auto Scaling Group'),
    ('Final: split into frontend, backend and database containers'),
    ('Final: CI/CD with GitHub Actions and deployment to Kubernetes');
