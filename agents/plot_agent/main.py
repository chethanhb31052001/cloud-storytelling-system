from database.operations import get_story, save_story_version
import time


def generate_plot(story_direction: str, title: str = "Untitled Story") -> str:
    """
    Generate a structured story plot from the user's direction.
    """

    if not story_direction or not story_direction.strip():
        raise ValueError("Story direction cannot be empty.")

    direction = story_direction.strip()
    story_title = title.strip() if title and title.strip() else "Untitled Story"

    plot = f"""
STORY PLOT

Title: {story_title}

Beginning:
The story begins with the following situation: {direction}

Development:
The main character faces an unexpected challenge.
As events unfold, new obstacles and conflicts emerge.

Climax:
The main character must make an important decision
that determines the direction of the story.

Resolution:
The consequences of that decision bring the story
towards a meaningful conclusion.

Theme:
Courage, change, and personal growth.
""".strip()

    return plot


def run_plot_agent(
    story_id: int,
    story_direction: str,
    max_retries: int = 3
) -> dict:
    """
    Generate a plot and save it to PostgreSQL.
    Handles optimistic concurrency conflicts.
    """

    for attempt in range(max_retries):
        story = get_story(story_id)

        if story is None:
            raise ValueError(f"Story {story_id} does not exist.")

        plot = generate_plot(
            story_direction=story_direction,
            title=story["title"]
        )

        result = save_story_version(
            story_id=story_id,
            expected_version=story["version"],
            content=story["content"] + "\n\n" + plot,
            agent="plot_agent"
        )

        if result["out_success"]:
            return {
                "agent": "plot_agent",
                "story_id": story_id,
                "version": result["out_new_version"],
                "plot": plot,
                "status": "success"
            }

        if attempt < max_retries - 1:
            time.sleep(0.2 * (attempt + 1))

    raise RuntimeError(
        "Plot Agent could not save the plot after repeated version conflicts."
    )


if __name__ == "__main__":
    print(generate_plot(
        "A young student discovers a mysterious hidden world.",
        "The Lost Kingdom"
    ))
