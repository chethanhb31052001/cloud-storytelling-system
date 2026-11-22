from database.operations import get_story, save_story_version
import time


def generate_dialogue(story_direction: str) -> str:
    """
    Generate conversations between story characters.
    """

    if not story_direction or not story_direction.strip():
        raise ValueError("Story direction cannot be empty.")

    dialogue = f"""
CHARACTER DIALOGUES

Scene: The discovery of a mysterious world.

Alex (Protagonist):
"I never imagined something like this could exist."

Maya (Supporting Character):
"We need to understand what we have discovered.
There may be more to this place than we realise."

The Shadow Keeper (Antagonist):
"You should never have entered this world.
Some secrets are meant to remain hidden."

Alex:
"We are not leaving until we discover the truth."

Maya:
"Whatever happens, we will face it together."

Story Context:
{story_direction}
""".strip()

    return dialogue


def run_dialogue_agent(
    story_id: int,
    story_direction: str,
    max_retries: int = 3
) -> dict:
    """
    Generate dialogue and save it to the shared story.
    """

    dialogue = generate_dialogue(story_direction)

    for attempt in range(max_retries):

        story = get_story(story_id)

        if story is None:
            raise ValueError(f"Story {story_id} does not exist.")

        result = save_story_version(
            story_id=story_id,
            expected_version=story["version"],
            content=story["content"] + "\n\n" + dialogue,
            agent="dialogue_agent"
        )

        if result["out_success"]:
            return {
                "agent": "dialogue_agent",
                "story_id": story_id,
                "version": result["out_new_version"],
                "dialogue": dialogue,
                "status": "success"
            }

        if attempt < max_retries - 1:
            time.sleep(0.2 * (attempt + 1))

    raise RuntimeError(
        "Dialogue Agent could not save after repeated version conflicts."
    )


if __name__ == "__main__":
    print(
        generate_dialogue(
            "A young student discovers a mysterious hidden world."
        )
    )