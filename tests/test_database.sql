\set ON_ERROR_STOP on
\pset pager off

SELECT version() AS postgres_version, current_database() AS database, now() AS run_at;

BEGIN;

CREATE FUNCTION pg_temp.check_result(p_name TEXT, p_ok BOOLEAN) RETURNS VOID
LANGUAGE plpgsql AS $$
BEGIN
    IF p_ok IS DISTINCT FROM TRUE THEN
        RAISE EXCEPTION 'FAIL: %', p_name;
    END IF;
    RAISE NOTICE 'PASS: %', p_name;
END;
$$;

DO $$
DECLARE
    v_id     INTEGER;
    s        RECORD;
    n        INTEGER;
    v_text   TEXT;
    v_failed BOOLEAN;
BEGIN
    -- create_story
    v_id := create_story('Test story', 'Initial plot', 'plot_agent');
    SELECT * INTO s FROM get_story(v_id);
    PERFORM pg_temp.check_result('create_story returns a story at version 1', s.version = 1 AND s.title = 'Test story' AND s.content = 'Initial plot' AND s.updated_by = 'plot_agent');
    SELECT count(*) INTO n FROM get_story_history(v_id);
    PERFORM pg_temp.check_result('create_story writes the initial history row', n = 1);

    -- get_story on a missing id
    SELECT count(*) INTO n FROM get_story(-1);
    PERFORM pg_temp.check_result('get_story returns no row for a missing story', n = 0);

    -- accepted update
    SELECT * INTO s FROM save_story_version(v_id, 1, 'Plot with characters', 'character_agent');
    PERFORM pg_temp.check_result('save with the current version succeeds', s.out_success AND s.out_new_version = 2 AND s.out_current_version = 2);
    SELECT * INTO s FROM get_story(v_id);
    PERFORM pg_temp.check_result('version increments exactly once', s.version = 2 AND s.content = 'Plot with characters' AND s.updated_by = 'character_agent');
    SELECT count(*) INTO n FROM get_story_history(v_id);
    PERFORM pg_temp.check_result('accepted update adds one history row', n = 2);

    -- history order
    SELECT string_agg(version::TEXT, ',' ORDER BY ordinality) INTO v_text
      FROM get_story_history(v_id) WITH ORDINALITY;
    PERFORM pg_temp.check_result('history is returned in ascending version order', v_text = '1,2');

    -- stale update
    SELECT * INTO s FROM save_story_version(v_id, 1, 'Stale dialogue', 'dialogue_agent');
    PERFORM pg_temp.check_result('stale save is rejected', NOT s.out_success AND s.out_new_version IS NULL AND s.out_current_version = 2);
    SELECT * INTO s FROM get_story(v_id);
    PERFORM pg_temp.check_result('stale save does not overwrite the story', s.version = 2 AND s.content = 'Plot with characters');
    SELECT count(*) INTO n FROM get_story_history(v_id);
    PERFORM pg_temp.check_result('stale save adds no history row', n = 2);
    SELECT count(*) INTO n FROM conflict_log
     WHERE story_id = v_id AND agent_name = 'dialogue_agent' AND expected_version = 1
       AND actual_version = 2 AND attempted_content = 'Stale dialogue';
    PERFORM pg_temp.check_result('stale save is recorded in conflict_log', n = 1);

    -- retry with the latest version
    SELECT * INTO s FROM save_story_version(v_id, 2, 'Plot, characters and dialogue', 'dialogue_agent');
    PERFORM pg_temp.check_result('retry with the latest version succeeds', s.out_success AND s.out_new_version = 3);

    -- missing story
    v_failed := FALSE;
    BEGIN
        PERFORM * FROM save_story_version(-1, 1, 'x', 'agent');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE;
    END;
    PERFORM pg_temp.check_result('save on a missing story raises an error', v_failed);

    -- input validation
    v_failed := FALSE;
    BEGIN PERFORM create_story('', 'x', 'agent');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('create_story rejects an empty title', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM create_story('Title', 'x', NULL);
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('create_story rejects a null agent', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM create_story('Title', 'x', '   ');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('create_story rejects a blank agent', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM * FROM save_story_version(v_id, 0, 'x', 'agent');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('save rejects an expected version below 1', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM * FROM save_story_version(v_id, 3, NULL, 'agent');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('save rejects null content', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM * FROM save_story_version(v_id, 3, 'x', '');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('save rejects an empty agent name', v_failed);

    v_failed := FALSE;
    BEGIN PERFORM * FROM save_story_version(NULL, 1, 'x', 'agent');
    EXCEPTION WHEN raise_exception THEN v_failed := TRUE; END;
    PERFORM pg_temp.check_result('save rejects a null story id', v_failed);

    -- unique (story_id, version)
    v_failed := FALSE;
    BEGIN
        INSERT INTO story_versions (story_id, version, content, created_by) VALUES (v_id, 1, 'dup', 'agent');
    EXCEPTION WHEN unique_violation THEN v_failed := TRUE;
    END;
    PERFORM pg_temp.check_result('duplicate (story_id, version) is rejected', v_failed);

    RAISE NOTICE 'ALL TESTS PASSED';
END;
$$;

ROLLBACK;
