from database.operations import get_story, save_story_version
import time


def edit_story(story_content: str) -> str:
    """
    Improve story readability, grammar and structure.
    """

    if not story_content or not story_content.strip():
        raise ValueError("Story content cannot be empty.")

    edited_content = story_content.strip()

    # Remove unnecessary blank lines
    lines = [line.rstrip() for line in edited_content.splitlines()]

    edited_content = "\n".join(lines)

    return edited_content


def run_editor_agent(
    story_id: int,
    max_retries: int = 3
) -> dict:
    """
    Retrieve, edit and save the story using PostgreSQL.
    """

    for attempt in range(max_retries):

        story = get_story(story_id)

        if story is None:
            raise ValueError(f"Story {story_id} does not exist.")

        edited_content = edit_story(story["content"])

        result = save_story_version(
            story_id=story_id,
            expected_version=story["version"],
            content=edited_content,
            agent="editor_agent"
        )

        if result["out_success"]:
            return {
                "agent": "editor_agent",
                "story_id": story_id,
                "version": result["out_new_version"],
                "edited_story": edited_content,
                "status": "success"
            }

        if attempt < max_retries - 1:
            time.sleep(0.2 * (attempt + 1))

    raise RuntimeError(
        "Editor Agent could not save after repeated version conflicts."
    )


if __name__ == "__main__":
    sample_story = """
    A young student discovers a mysterious hidden world.


    The adventure begins.
    """

    print(edit_story(sample_story))