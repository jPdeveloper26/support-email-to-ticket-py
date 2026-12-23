from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import ValidationError

from .prompt import SYSTEM_PROMPT, build_user_message, validate_email
from .ticket import TICKET_JSON_SCHEMA, Ticket

DEFAULT_MODEL = "claude-haiku-5-5"
TOOL_NAME = "create_ticket"


class MessagesClient(Protocol):
    """Anything with a messages.create() like the Anthropic client. Tests pass a fake."""

    @property
    def messages(self) -> Any: ...


@dataclass
class ClassifyResult:
    ticket: Ticket
    attempts: int
    usage: dict[str, int] = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})


def classify_email(
    raw_email: str,
    client: MessagesClient,
    model: str = DEFAULT_MODEL,
    max_attempts: int = 2,
) -> ClassifyResult:
    email = validate_email(raw_email)
    usage = {"input_tokens": 0, "output_tokens": 0}
    last_problem = ""

    for attempt in range(1, max_attempts + 1):
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=[
                {
                    "name": TOOL_NAME,
                    "description": "Create a support ticket from the customer's email.",
                    "input_schema": TICKET_JSON_SCHEMA,
                    "strict": True,
                }
            ],
            tool_choice={"type": "tool", "name": TOOL_NAME},
            messages=[{"role": "user", "content": build_user_message(email)}],
        )

        usage["input_tokens"] += response.usage.input_tokens
        usage["output_tokens"] += response.usage.output_tokens

        if response.stop_reason == "refusal":
            raise RuntimeError("The model declined to process this email.")

        if response.stop_reason == "max_tokens":
            last_problem = "the response was cut off (max_tokens)"
            continue

        tool_use = next(
            (block for block in response.content if block.type == "tool_use" and block.name == TOOL_NAME),
            None,
        )
        if tool_use is None or response.stop_reason == "schema_enforcement_failed":
            last_problem = "no valid create_ticket call in the response"
            continue

        try:
            return ClassifyResult(ticket=Ticket.model_validate(tool_use.input), attempts=attempt, usage=usage)
        except ValidationError as error:
            last_problem = "; ".join(
                f"{'.'.join(str(part) for part in issue['loc']) or 'input'}: {issue['msg']}" for issue in error.errors()
            )

    raise RuntimeError(f"Could not get a valid ticket after {max_attempts} attempts: {last_problem}")
