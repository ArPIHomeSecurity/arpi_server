from typing import Any

from fastmcp import Context
from fastmcp.exceptions import ToolError
from mcp.types import ElicitRequest, ElicitRequestFormParams, ElicitResult, InputRequiredResult

MODERN_PROTOCOL_VERSION = "2026-07-28"


def uses_guard_elicitation(ctx: Context) -> bool:
    """Return whether the active connection requires modern guard elicitation."""
    request_context = ctx.request_context
    return (
        request_context is not None
        and request_context.protocol_version >= MODERN_PROTOCOL_VERSION
    )


def request_guard_input(
    key: str,
    message: str,
    properties: dict[str, dict[str, Any]],
) -> InputRequiredResult:
    """Build a stateless elicitation request for a modern MCP client."""
    requested_schema = {
        "type": "object",
        "properties": properties,
        "required": list(properties),
    }
    request = ElicitRequest(
        params=ElicitRequestFormParams(
            message=message,
            requested_schema=requested_schema,
        )
    )
    return InputRequiredResult(input_requests={key: request})


def get_guard_input(ctx: Context, key: str) -> dict[str, Any] | None:
    """Read and validate an accepted answer from a modern MCP client."""
    responses = ctx.input_responses
    if responses is None:
        return None

    response = responses.get(key)
    if not isinstance(response, ElicitResult):
        raise ToolError("Missing elicitation response.")
    if response.action != "accept" or response.content is None:
        raise ToolError("Configuration request was not accepted.")

    return dict(response.content)
