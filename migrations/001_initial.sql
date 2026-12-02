CREATE TABLE IF NOT EXISTS images (
    id TEXT PRIMARY KEY, metadata TEXT NOT NULL, vision_model TEXT NOT NULL,
    flagged INTEGER NOT NULL, vector TEXT, embedding_model TEXT
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL,
    brief TEXT NOT NULL, vector TEXT, embedding_model TEXT
);
CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY, kind TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS items (
    job INTEGER NOT NULL REFERENCES jobs, target TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'queued', attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT, PRIMARY KEY(job,target)
);
CREATE INDEX IF NOT EXISTS pending ON items(state,job);
CREATE TABLE IF NOT EXISTS calls (
    id INTEGER PRIMARY KEY, job INTEGER NOT NULL, target TEXT NOT NULL,
    operation TEXT NOT NULL, model TEXT NOT NULL, cost_usd REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'started', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS suggestions (
    post INTEGER NOT NULL REFERENCES posts, image TEXT NOT NULL REFERENCES images,
    score REAL NOT NULL, accepted INTEGER NOT NULL, reason TEXT NOT NULL,
    PRIMARY KEY(post,image)
);
CREATE TABLE IF NOT EXISTS reviews (
    post INTEGER NOT NULL, image TEXT NOT NULL, decision TEXT NOT NULL,
    PRIMARY KEY(post,image), FOREIGN KEY(post,image) REFERENCES suggestions
);
