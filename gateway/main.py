from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from coordinator.main import run_storytelling_workflow
from database.operations import get_story

app = FastAPI(
    title="Cloud Storytelling System",
    description="Multi-agent AI storytelling application",
    version="1.0.0"
)


class StoryRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    story_direction: str = Field(..., min_length=1)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Cloud Storytelling System"
    }


@app.get("/metrics", include_in_schema=False)
def metrics():
    # Prometheus scrapes this endpoint to read the application metrics.
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


@app.post("/stories")
def create_story(request: StoryRequest):
    try:
        result = run_storytelling_workflow(
            title=request.title,
            story_direction=request.story_direction
        )
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.get("/stories/{story_id}")
def retrieve_story(story_id: int):
    try:
        story = get_story(story_id)

        if story is None:
            raise HTTPException(
                status_code=404,
                detail="Story not found"
            )

        return story

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve story"
        )