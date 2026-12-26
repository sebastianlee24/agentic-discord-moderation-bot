-- Discord IDs are decimal text. Timestamps are UTC Unix milliseconds.
CREATE TABLE messages (
    message_id TEXT NOT NULL PRIMARY KEY,
    guild_id TEXT NOT NULL,
    channel_id TEXT NOT NULL,
    author_id TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    received_at INTEGER NOT NULL,
    current_text TEXT NOT NULL,
    edited_at INTEGER,
    deleted_at INTEGER
);

CREATE INDEX messages_guild_channel_created_at_idx
    ON messages (guild_id, channel_id, created_at);

CREATE INDEX messages_guild_author_idx
    ON messages (guild_id, author_id);

CREATE INDEX messages_received_at_idx
    ON messages (received_at);

CREATE TABLE reader_runs (
    message_id TEXT NOT NULL PRIMARY KEY REFERENCES messages (message_id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('queued', 'running', 'completed', 'failed', 'interrupted')),
    stage TEXT,
    started_at INTEGER,
    ended_at INTEGER,
    failure_code TEXT,
    input_text TEXT,
    context_json TEXT,
    model_id TEXT,
    verdict TEXT CHECK (verdict IN ('clean', 'flagged')),
    moderation_reason TEXT,
    moderation_confidence REAL CHECK (moderation_confidence BETWEEN 0.0 AND 1.0),
    moderation_severity REAL CHECK (moderation_severity BETWEEN 0.0 AND 1.0),
    moderation_agent_status TEXT CHECK (moderation_agent_status IN ('completed', 'failed', 'timed_out')),
    triage_path TEXT CHECK (triage_path IN ('question', 'moderation_command', 'none')),
    triage_confidence REAL CHECK (triage_confidence BETWEEN 0.0 AND 1.0)
);
