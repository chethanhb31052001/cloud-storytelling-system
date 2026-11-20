from database.connection import get_connection


def create_story(title, content, agent="coordinator"):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT create_story(%s, %s, %s)",
                (title, content, agent)
            )
            result = cursor.fetchone()

    return result[0]


def get_story(story_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_story(%s)",
                (story_id,)
            )
            result = cursor.fetchone()

            if result is None:
                return None

            columns = [col.name for col in cursor.description]

    return dict(zip(columns, result))


def save_story_version(story_id, expected_version, content, agent):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM save_story_version(%s, %s, %s, %s)",
                (story_id, expected_version, content, agent)
            )
            result = cursor.fetchone()
            columns = [col.name for col in cursor.description]

    return dict(zip(columns, result))


def get_story_history(story_id):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM get_story_history(%s)",
                (story_id,)
            )
            results = cursor.fetchall()
            columns = [col.name for col in cursor.description]

    return [
        dict(zip(columns, row))
        for row in results
    ]