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
