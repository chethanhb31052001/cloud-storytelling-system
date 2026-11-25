import os
import time
import httpx
from prometheus_client import Counter, Histogram

from database.operations import create_story, get_story


AGENT_REQUESTS = Counter(
    "storytelling_agent_requests_total",
    "HTTP requests made by the coordinator to agent services",
    ["agent", "status"]
)

AGENT_RESPONSE_SECONDS = Histogram(
    "storytelling_agent_response_seconds",
    "Response time for agent service requests",
    ["agent"]
)


AGENT_SERVICES = {
    "plot": os.getenv("PLOT_AGENT_URL", "http://plot-agent:8000"),
    "character": os.getenv("CHARACTER_AGENT_URL", "http://character-agent:8000"),
    "dialogue": os.getenv("DIALOGUE_AGENT_URL", "http://dialogue-agent:8000"),
    "editor": os.getenv("EDITOR_AGENT_URL", "http://editor-agent:8000"),
}


def call_agent(agent_name: str, story_id: int, story_direction: str = None) -> dict:
    payload = {"story_id": story_id}

    if story_direction is not None:
        payload["story_direction"] = story_direction

    url = f"{AGENT_SERVICES[agent_name]}/run"

    started = time.perf_counter()

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()

        AGENT_REQUESTS.labels(agent_name, "success").inc()
        return result

    except httpx.HTTPError as error:
        AGENT_REQUESTS.labels(agent_name, "error").inc()
        raise RuntimeError(
            f"{agent_name.title()} Agent service request failed: {error}"
        ) from error

    finally:
        AGENT_RESPONSE_SECONDS.labels(agent_name).observe(
            time.perf_counter() - started
        )


def run_storytelling_workflow(
    title: str,
    story_direction: str
) -> dict:
    """Coordinate independent agent services to create a complete story."""

    if not title.strip():
        raise ValueError("Story title cannot be empty.")

    if not story_direction.strip():
        raise ValueError("Story direction cannot be empty.")

    story_id = create_story(title, story_direction, "coordinator")

    print(f"\nStory created successfully. ID: {story_id}")

    print("\nCalling Plot Agent service...")
    plot_result = call_agent("plot", story_id, story_direction)

    print("\nCalling Character Agent service...")
    character_result = call_agent("character", story_id, story_direction)

    print("\nCalling Dialogue Agent service...")
    dialogue_result = call_agent("dialogue", story_id, story_direction)

    print("\nCalling Editor Agent service...")
    editor_result = call_agent("editor", story_id)

    final_story = get_story(story_id)

    return {
        "story_id": story_id,
        "title": final_story["title"],
        "final_version": final_story["version"],
        "status": "completed",
        "agents": {
            "plot": plot_result["status"],
            "character": character_result["status"],
            "dialogue": dialogue_result["status"],
            "editor": editor_result["status"]
        },
        "content": final_story["content"]
    }


if __name__ == "__main__":
    result = run_storytelling_workflow(
        title="The Hidden World",
        story_direction="A young student discovers a mysterious hidden world."
    )

    print("\n========== FINAL STORY ==========")
    print("Story ID:", result["story_id"])
    print("Version:", result["final_version"])
    print("Status:", result["status"])
    print("\n", result["content"])
