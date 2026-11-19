-- Run as a superuser, connected to the storytelling database.
-- The password is supplied on the command line and is never stored in this file:
--   psql -U postgres -d storytelling -v app_password="<choose a password>" -f database/roles.sql

SELECT format('CREATE ROLE story_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'story_app')
\gexec

ALTER ROLE story_app PASSWORD :'app_password';

SELECT format('GRANT CONNECT ON DATABASE %I TO story_app', current_database()) \gexec

GRANT USAGE ON SCHEMA public TO story_app;
GRANT SELECT, INSERT, UPDATE ON stories, story_versions, conflict_log TO story_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO story_app;
GRANT EXECUTE ON FUNCTION create_story(TEXT, TEXT, TEXT) TO story_app;
GRANT EXECUTE ON FUNCTION get_story(INTEGER) TO story_app;
GRANT EXECUTE ON FUNCTION get_story_history(INTEGER) TO story_app;
GRANT EXECUTE ON FUNCTION save_story_version(INTEGER, INTEGER, TEXT, TEXT) TO story_app;
