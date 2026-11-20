from database.operations import create_story, get_story
from agents.editor_agent.main import run_editor_agent


def test_editor_agent_saves_story():

    story_id = create_story(
        "Editor Agent Test",
        "A young student discovers a mysterious hidden world.\n\n\nThe adventure begins.",
        "coordinator"
    )

    result = run_editor_agent(story_id)

    updated_story = get_story(story_id)

    assert result["status"] == "success"
    assert result["agent"] == "editor_agent"
    assert updated_story["version"] == 2
    assert "editor_agent" == updated_story["updated_by"]

    print("\nEditor Agent database integration successful!")
    print("Story ID:", story_id)
    print("Version:", updated_story["version"])


if __name__ == "__main__":
    test_editor_agent_saves_story()