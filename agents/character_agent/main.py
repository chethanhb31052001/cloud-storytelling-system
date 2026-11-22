from database.operations import get_story, save_story_version
import time


def generate_characters(story_direction: str) -> str:
    """
    Generate character profiles based on the story direction.
    """

    if not story_direction or not story_direction.strip():
        raise ValueError("Story direction cannot be empty.")

    characters = f"""
CHARACTER PROFILES

1. Protagonist
Name: Alex
Role: Main character
Background: A curious individual connected to the following story:
{story_direction}

Personality:
- Curious
- Determined
- Courageous

Motivation:
To discover the truth and overcome unexpected challenges.

2. Supporting Character
Name: Maya
Role: Trusted friend
Personality:
- Intelligent
- Supportive
- Resourceful

Motivation:
To help the protagonist succeed.

3. Antagonist
Name: The Shadow Keeper
Role: Main opposing force
Personality:
- Mysterious
- Strategic
- Powerful

Motivation:
To protect a secret that could change the world.
""".strip()

    return characters


def run_character_agent(
    story_id: int,
    story_direction: str,
    max_retries: int = 3
) -> dict:
    """
    Generate characters and save them to the shared story.
    """

    characters = generate_characters(story_direction)

    for attempt in range(max_retries):

        story = get_story(story_id)

        if story is None:
            raise ValueError(f"Story {story_id} does not exist.")

        result = save_story_version(
            story_id=story_id,
            expected_version=story["version"],
            content=story["content"] + "\n\n" + characters,
            agent="character_agent"
        )

        if result["out_success"]:
            return {
                "agent": "character_agent",
                "story_id": story_id,
                "version": result["out_new_version"],
                "characters": characters,
                "status": "success"
            }

        if attempt < max_retries - 1:
            time.sleep(0.2 * (attempt + 1))

    raise RuntimeError(
        "Character Agent could not save after repeated version conflicts."
    )


if __name__ == "__main__":
    print(
        generate_characters(
            "A young student discovers a mysterious hidden world."
        )
    )