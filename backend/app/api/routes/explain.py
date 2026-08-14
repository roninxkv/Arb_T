from fastapi import APIRouter, HTTPException

from app.ai.registry import get_explainer
from app.schemas.explain import ExplainRequest, ExplainResponse

router = APIRouter()


@router.post("/explain", response_model=ExplainResponse)
def post_explain(body: ExplainRequest) -> ExplainResponse:
    explainer = get_explainer()
    try:
        text = explainer.explain(body.kind, body.data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    return ExplainResponse(kind=body.kind, text=text, source=explainer.name)
