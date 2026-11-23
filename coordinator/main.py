import time

from prometheus_client import Counter, Histogram

from database.operations import create_story, get_story

from agents.plot_agent.main import run_plot_agent
from agents.character_agent.main import run_character_agent
from agents.dialogue_agent.main import run_dialogue_agent
from agents.editor_agent.main import run_editor_agent


# --- Monitoring metrics (read by Prometheus through GET /metrics) ---
AGENT_REQUESTS = Counter(
    "agent_requests_total",
    "Number of requests sent to each agent",
    ["agent", "status"]
)

AGENT_RESPONSE_SECONDS = Histogram(
    "agent_response_seconds",
    "Time each agent takes to respond",
    ["agent"]
)


def _run_agent(agent_name, agent_function, *args):
    """
    Run one agent and record how many times it was called and how long it took.
    The agent's own behaviour is not changed.
    """
    start = time.perf_counter()

    try:
        result = agent_function(*args)
        AGENT_REQUESTS.labels(agent=agent_name, status="success").inc()
        return result

    except Exception:
        AGENT_REQUESTS.labels(agent=agent_name, status="error").inc()
        raise

    finally:
        AGENT_RESPONSE_SECONDS.labels(agent=agent_name).observe(
            time.perf_counter() - start
        )


def run_storytelling_workflow(
    title: str,
    story_direction: str
) -> dict:
    """
    Coordinate all four agents to create a complete story.
    """

    if not title.strip():
        raise ValueError("Story title cannot be empty.")

    if not story_direction.strip():
        raise ValueError("Story direction cannot be empty.")

    # Step 1: Create the story
    story_id = create_story(
        title,
        story_direction,
        "coordinator"
    )

    print(f"\nStory created successfully. ID: {story_id}")

    # Step 2: Generate plot
    print("\nRunning Plot Agent...")
    plot_result = _run_agent(
        "plot",
        run_plot_agent,
        story_id,
        story_direction
    )

    # Step 3: Generate characters
    print("\nRunning Character Agent...")
    character_result = _run_agent(
        "character",
        run_character_agent,
        story_id,
        story_direction
    )

    # Step 4: Generate dialogue
    print("\nRunning Dialogue Agent...")
    dialogue_result = _run_agent(
        "dialogue",
        run_dialogue_agent,
        story_id,
        story_direction
    )

    # Step 5: Edit the complete story
    print("\nRunning Editor Agent...")
    editor_result = _run_agent(
        "editor",
        run_editor_agent,
        story_id
    )

    # Step 6: Retrieve final story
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
        story_direction=(
            "A young student discovers a mysterious hidden world."
        )
    )

    print("\n========== FINAL STORY ==========")
    print("Story ID:", result["story_id"])
    print("Version:", result["final_version"])
    print("Status:", result["status"])
    print("\n", result["content"])