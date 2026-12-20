CREATE TABLE IF NOT EXISTS password_resets(token text PRIMARY KEY,user_id text REFERENCES users ON DELETE CASCADE,expires bigint NOT NULL);
