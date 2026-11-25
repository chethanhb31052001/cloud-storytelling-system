from database.operations import create_story, get_story
from agents.character_agent.main import run_character_agent


def test_character_agent_saves_characters():

    story_id = create_story(
        "Character Agent Test",
        "A young student discovers a mysterious hidden world.",
        "coordinator"
    )

    result = run_character_agent(
        story_id,
        "A young student discovers a mysterious hidden world."
    )

    updated_story = get_story(story_id)

    assert result["status"] == "success"
    assert result["agent"] == "character_agent"
    assert updated_story["version"] == 2
    assert "CHARACTER PROFILES" in updated_story["content"]

    print("\nCharacter Agent database integration successful!")
    print("Story ID:", story_id)
    print("Version:", updated_story["version"])


if __name__ == "__main__":
    test_character_agent_saves_characters()