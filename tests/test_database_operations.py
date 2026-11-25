from database.operations import (
    create_story,
    get_story,
    save_story_version,
    get_story_history
)


def test_database_operations():

    # 1. Create a story
    story_id = create_story(
        "Application Test Story",
        "This is the first version of our story.",
        "coordinator"
    )

    print("\nCreated Story ID:", story_id)

    # 2. Retrieve the story
    story = get_story(story_id)

    assert story is not None
    assert story["version"] == 1

    print("Story retrieved successfully:", story)

    # 3. Save a new version
    result = save_story_version(
        story_id,
        1,
        "This is the second version of our story.",
        "plot_agent"
    )

    print("Save result:", result)

    assert result["out_success"] is True

    # 4. Retrieve updated story
    updated_story = get_story(story_id)

    assert updated_story["version"] == 2

    print("Updated story:", updated_story)

    # 5. Retrieve story history
    history = get_story_history(story_id)

    assert len(history) == 2

    print("Story history:", history)

    print("\nAll database operations passed!")


if __name__ == "__main__":
    test_database_operations()