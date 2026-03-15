from __future__ import annotations

from typing import Any, TypeVar

from agno.agent import Agent
from agno.models.openai import OpenAIChat
from pydantic import BaseModel

from app.config import Settings


SchemaT = TypeVar("SchemaT", bound=BaseModel)


def build_agent(
    *,
    name: str,
    instructions: str,
    output_schema: type[SchemaT],
    settings: Settings,
) -> Agent:
    return Agent(
        name=name,
        model=OpenAIChat(
            id=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0,
        ),
        instructions=instructions,
        output_schema=output_schema,
        markdown=False,
        telemetry=False,
        debug_mode=settings.agno_debug,
        retries=1,
    )


def run_with_optional_agent(
    *,
    settings: Settings,
    name: str,
    instructions: str,
    output_schema: type[SchemaT],
    payload: Any,
    fallback,
) -> SchemaT:
    if not settings.model_agents_enabled:
        return fallback(payload)

    agent = build_agent(
        name=name,
        instructions=instructions,
        output_schema=output_schema,
        settings=settings,
    )
    run_output = agent.run(payload)
    content = run_output.content
    if isinstance(content, output_schema):
        return content
    return output_schema.model_validate(content)

