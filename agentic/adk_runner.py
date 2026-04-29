import logging
from dataclasses import dataclass
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class WorkflowRunResult:
    final_response: str
    state: dict[str, Any]


def _content_text(content: types.Content | None) -> str:
    if content is None or not content.parts:
        return ""
    chunks: list[str] = []
    for part in content.parts:
        text = getattr(part, "text", None)
        if text:
            chunks.append(text)
    return "".join(chunks).strip()


async def run_in_memory_workflow(
    *,
    root_agent: Any,
    prompt: str,
    initial_state: dict[str, Any] | None = None,
    app_name: str | None = None,
    user_id: str = "local-agentic-user",
) -> WorkflowRunResult:
    workflow_app_name = app_name or settings.ADK_APP_NAME
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name=workflow_app_name,
        session_service=session_service,
    )

    session = await session_service.create_session(
        app_name=workflow_app_name,
        user_id=user_id,
        state=initial_state or {},
    )

    final_response = ""
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    async for event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=message,
    ):
        if event.is_final_response():
            final_response = _content_text(event.content)

    current_session = await session_service.get_session(
        app_name=workflow_app_name,
        user_id=user_id,
        session_id=session.id,
    )
    state = dict(getattr(current_session, "state", {}) or {})

    logger.debug(
        "ADK workflow finished app=%s state_keys=%s",
        workflow_app_name,
        sorted(state.keys()),
    )
    return WorkflowRunResult(final_response=final_response, state=state)
