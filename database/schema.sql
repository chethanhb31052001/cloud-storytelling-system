CREATE TABLE IF NOT EXISTS stories (
    id          SERIAL PRIMARY KEY,
    title       TEXT        NOT NULL CHECK (btrim(title) <> ''),
    content     TEXT        NOT NULL DEFAULT '',
    version     INTEGER     NOT NULL DEFAULT 1 CHECK (version >= 1),
    updated_by  TEXT        NOT NULL DEFAULT 'system' CHECK (btrim(updated_by) <> ''),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS story_versions (
    id          SERIAL PRIMARY KEY,
    story_id    INTEGER     NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    version     INTEGER     NOT NULL CHECK (version >= 1),
    content     TEXT        NOT NULL,
    created_by  TEXT        NOT NULL CHECK (btrim(created_by) <> ''),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (story_id, version)
);

CREATE TABLE IF NOT EXISTS conflict_log (
    id                SERIAL PRIMARY KEY,
    story_id          INTEGER     NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    agent_name        TEXT        NOT NULL CHECK (btrim(agent_name) <> ''),
    expected_version  INTEGER     NOT NULL,
    actual_version    INTEGER     NOT NULL,
    attempted_content TEXT        NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_story_versions_story ON story_versions (story_id, version DESC);
CREATE INDEX IF NOT EXISTS idx_conflict_log_story   ON conflict_log (story_id, created_at DESC);

CREATE OR REPLACE FUNCTION create_story(p_title TEXT, p_content TEXT, p_agent TEXT)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_id INTEGER;
BEGIN
    IF p_title IS NULL OR btrim(p_title) = '' THEN
        RAISE EXCEPTION 'title must not be empty';
    END IF;
    IF p_agent IS NULL OR btrim(p_agent) = '' THEN
        RAISE EXCEPTION 'agent name must not be empty';
    END IF;

    INSERT INTO stories (title, content, version, updated_by)
    VALUES (p_title, COALESCE(p_content, ''), 1, p_agent)
    RETURNING id INTO v_id;

    INSERT INTO story_versions (story_id, version, content, created_by)
    VALUES (v_id, 1, COALESCE(p_content, ''), p_agent);

    RETURN v_id;
END;
$$;

CREATE OR REPLACE FUNCTION get_story(p_story_id INTEGER)
RETURNS TABLE (story_id INTEGER, title TEXT, content TEXT, version INTEGER, updated_by TEXT, updated_at TIMESTAMPTZ)
LANGUAGE sql
STABLE
AS $$
    SELECT s.id, s.title, s.content, s.version, s.updated_by, s.updated_at
    FROM stories s
    WHERE s.id = p_story_id;
$$;

CREATE OR REPLACE FUNCTION get_story_history(p_story_id INTEGER)
RETURNS TABLE (version INTEGER, content TEXT, created_by TEXT, created_at TIMESTAMPTZ)
LANGUAGE sql
STABLE
AS $$
    SELECT v.version, v.content, v.created_by, v.created_at
    FROM story_versions v
    WHERE v.story_id = p_story_id
    ORDER BY v.version;
$$;

CREATE OR REPLACE FUNCTION save_story_version(
    p_story_id         INTEGER,
    p_expected_version INTEGER,
    p_content          TEXT,
    p_agent            TEXT
)
RETURNS TABLE (out_success BOOLEAN, out_new_version INTEGER, out_current_version INTEGER)
LANGUAGE plpgsql
AS $$
DECLARE
    v_new     INTEGER;
    v_current INTEGER;
BEGIN
    IF p_story_id IS NULL THEN
        RAISE EXCEPTION 'story id must not be null';
    END IF;
    IF p_expected_version IS NULL OR p_expected_version < 1 THEN
        RAISE EXCEPTION 'expected version must be 1 or greater';
    END IF;
    IF p_content IS NULL THEN
        RAISE EXCEPTION 'content must not be null';
    END IF;
    IF p_agent IS NULL OR btrim(p_agent) = '' THEN
        RAISE EXCEPTION 'agent name must not be empty';
    END IF;

    UPDATE stories
       SET content    = p_content,
           version    = version + 1,
           updated_by = p_agent,
           updated_at = now()
     WHERE id = p_story_id
       AND version = p_expected_version
    RETURNING version INTO v_new;

    IF FOUND THEN
        INSERT INTO story_versions (story_id, version, content, created_by)
        VALUES (p_story_id, v_new, p_content, p_agent);

        RETURN QUERY SELECT TRUE, v_new, v_new;
        RETURN;
    END IF;

    SELECT s.version INTO v_current FROM stories s WHERE s.id = p_story_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'story % does not exist', p_story_id;
    END IF;

    INSERT INTO conflict_log (story_id, agent_name, expected_version, actual_version, attempted_content)
    VALUES (p_story_id, p_agent, p_expected_version, v_current, p_content);

    RETURN QUERY SELECT FALSE, NULL::INTEGER, v_current;
END;
$$;
