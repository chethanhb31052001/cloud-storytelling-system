import os

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from agents.plot_agent.main import run_plot_agent
from agents.character_agent.main import run_character_agent
from agents.dialogue_agent.main import run_dialogue_agent
from agents.editor_agent.main import run_editor_agent


AGENT_NAME = os.getenv("AGENT_NAME", "").strip().lower()

AGENT_RUNNERS = {
    "plot": run_plot_agent,
    "character": run_character_agent,
    "dialogue": run_dialogue_agent,
    "editor": run_editor_agent,
}

if AGENT_NAME not in AGENT_RUNNERS:
    raise RuntimeError(
        "AGENT_NAME must be plot, character, dialogue or editor."
    )


app = FastAPI(
    title=f"{AGENT_NAME.title()} Agent Service",
    version="1.0.0"
)


class AgentRequest(BaseModel):
    story_id: int
    story_direction: str | None = None


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "agent": AGENT_NAME
    }


@app.post("/run")
def run_agent(request: AgentRequest):
    try:
        runner = AGENT_RUNNERS[AGENT_NAME]

        if AGENT_NAME == "editor":
            result = runner(request.story_id)
        else:
            if not request.story_direction or not request.story_direction.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Story direction cannot be empty."
                )

            result = runner(
                request.story_id,
                request.story_direction
            )

        return result

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Agent execution failed."
        )
