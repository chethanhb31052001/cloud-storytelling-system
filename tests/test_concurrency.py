"""Concurrent update test for save_story_version.

Several independent database sessions (separate psql processes) are opened and
each one waits until the same instant, chosen by the database server clock,
then tries to save the same story using the same expected version.
Exactly one must succeed; every other session must be rejected and logged.

Requires only the psql command line client on PATH. No Python packages are
needed. Connection settings come from the standard PostgreSQL environment
variables (PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD). Defaults:
localhost, 5432, database "storytelling", user "postgres".

The test creates its own story and deletes it afterwards.

Usage:
    python tests/test_concurrency.py [number_of_writers]   (default 2)
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

WRITERS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
if WRITERS < 2:
    sys.exit("number_of_writers must be at least 2")

ENV = dict(os.environ)
ENV.setdefault("PGHOST", "localhost")
ENV.setdefault("PGPORT", "5432")
ENV.setdefault("PGDATABASE", "storytelling")
ENV.setdefault("PGUSER", "postgres")


def psql(sql):
    result = subprocess.run(
        ["psql", "-X", "-w", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-f", "-"],
        input=sql,
        capture_output=True,
        text=True,
        env=ENV,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def delete_story(story_id):
    psql(f"DELETE FROM stories WHERE id = {story_id};")


story_id = int(psql("SELECT create_story('Concurrency test', 'start', 'test_runner');"))
failures = []

try:
    start_at = psql("SELECT (clock_timestamp() + interval '3 seconds')::text;")

    def attempt(n):
        sql = (
            f"SELECT pg_sleep(greatest(0, extract(epoch FROM ('{start_at}'::timestamptz - clock_timestamp()))));\n"
            f"SELECT out_success FROM save_story_version({story_id}, 1, 'update from agent_{n}', 'agent_{n}');\n"
        )
        return n, psql(sql) == "t"

    with ThreadPoolExecutor(max_workers=WRITERS) as pool:
        results = list(pool.map(attempt, range(WRITERS)))

    winners = [n for n, ok in results if ok]
    accepted = len(winners)
    rejected = WRITERS - accepted

    logged = int(psql(f"SELECT count(*) FROM conflict_log WHERE story_id = {story_id};"))
    final_version = int(psql(f"SELECT version FROM stories WHERE id = {story_id};"))
    final_content = psql(f"SELECT content FROM stories WHERE id = {story_id};")
    history_rows = int(psql(f"SELECT count(*) FROM story_versions WHERE story_id = {story_id};"))
    history_v2 = psql(f"SELECT content FROM story_versions WHERE story_id = {story_id} AND version = 2;")
    rejected_in_history = int(psql(
        f"SELECT count(*) FROM story_versions WHERE story_id = {story_id} "
        f"AND content LIKE 'update from agent_%' AND version <> 2;"
    ))

    winner_text = f"update from agent_{winners[0]}" if accepted == 1 else None

    checks = [
        ("exactly one update accepted", accepted == 1),
        ("all other updates rejected", rejected == WRITERS - 1),
        ("one conflict logged per rejected update", logged == rejected),
        ("story advanced by exactly one version", final_version == 2),
        ("story holds the accepted content", winner_text is not None and final_content == winner_text),
        ("history holds the accepted version only", history_rows == 2 and history_v2 == winner_text and rejected_in_history == 0),
    ]
    for name, ok in checks:
        print(("PASS: " if ok else "FAIL: ") + name)
        if not ok:
            failures.append(name)

    print(f"\nWriters: {WRITERS}  Accepted: {accepted}  Rejected: {rejected}  Conflicts logged: {logged}  Final version: {final_version}")
finally:
    delete_story(story_id)

print("RESULT: " + ("PASS" if not failures else "FAIL"))
sys.exit(1 if failures else 0)
