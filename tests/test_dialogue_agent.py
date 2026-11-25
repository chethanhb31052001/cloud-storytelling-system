from database.operations import create_story, get_story
from agents.dialogue_agent.main import run_dialogue_agent


def test_dialogue_agent_saves_dialogue():

    story_id = create_story(
        "Dialogue Agent Test",
        "A young student discovers a mysterious hidden world.",
        "coordinator"
    )

    result = run_dialogue_agent(
        story_id,
        "A young student discovers a mysterious hidden world."
    )

    updated_story = get_story(story_id)

    assert result["status"] == "success"
    assert result["agent"] == "dialogue_agent"
    assert updated_story["version"] == 2
    assert "CHARACTER DIALOGUES" in updated_story["content"]

    print("\nDialogue Agent database integration successful!")
    print("Story ID:", story_id)
    print("Version:", updated_story["version"])


if __name__ == "__main__":
    test_dialogue_agent_saves_dialogue()