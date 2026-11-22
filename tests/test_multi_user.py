from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient

from gateway.main import app


def submit_story(payload):
    with TestClient(app) as client:
        return client.post("/stories", json=payload)


def test_multiple_users_can_create_stories():
    user_requests = [
        {
            "title": "User One Story",
            "story_direction": "A detective discovers a hidden city."
        },
        {
            "title": "User Two Story",
            "story_direction": "An astronaut discovers a new planet."
        }
    ]

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(submit_story, user_requests))

    assert all(response.status_code == 200 for response in responses)

    results = [response.json() for response in responses]

    story_ids = [result["story_id"] for result in results]

    assert len(set(story_ids)) == 2

    assert results[0]["title"] == "User One Story"
    assert results[1]["title"] == "User Two Story"

    assert results[0]["status"] == "completed"
    assert results[1]["status"] == "completed"

    print("\nMulti-user test passed!")
    print("User 1 Story ID:", story_ids[0])
    print("User 2 Story ID:", story_ids[1])