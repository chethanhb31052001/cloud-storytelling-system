from database.operations import create_story, get_story
from agents.plot_agent.main import run_plot_agent


def test_plot_agent_saves_story():

    story_id = create_story(
        "The Hidden World",
        "A young student discovers a mysterious hidden world.",
        "coordinator"
    )

    result = run_plot_agent(
        story_id,
        "A young student discovers a mysterious hidden world."
    )

    updated_story = get_story(story_id)

    assert result["status"] == "success"
    assert result["agent"] == "plot_agent"
    assert updated_story["version"] == 2
    assert "STORY PLOT" in updated_story["content"]

    print("\nPlot Agent database integration successful!")
    print("Story ID:", story_id)
    print("Version:", updated_story["version"])


if __name__ == "__main__":
    test_plot_agent_saves_story()