from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal[
    "billing",
    "bug",
    "how_to",
    "account_access",
    "hosting_performance",
    "security",
    "feature_request",
    "not_support",
]
Urgency = Literal["low", "normal", "high", "critical"]


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category = Field(
        description="Best single category. Use not_support for spam, sales pitches and anything that isn't a request for help."
    )
    urgency: Urgency = Field(
        description="critical: site down, checkout broken or a security incident. high: a key feature broken. "
        "normal: most requests. low: questions and nice-to-haves."
    )
    site: str | None = Field(
        description="The website domain the email is about, such as example.com, or null if none is mentioned."
    )
    summary: str = Field(description="One or two plain sentences an agent can read in five seconds.")
    suggested_reply: str = Field(
        description="A short, friendly first reply to the customer. Don't promise fixes, timelines or refunds."
    )
    needs_human: bool = Field(
        description="true when the request involves money, security, legal issues, an angry customer, "
        "or anything you are unsure about."
    )

    @field_validator("summary", "suggested_reply")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty")
        return value


def _strip_titles(node: Any) -> Any:
    # Pydantic adds "title" to every field. Strict tool schemas don't need it, so drop it.
    if isinstance(node, dict):
        return {key: _strip_titles(value) for key, value in node.items() if key != "title"}
    if isinstance(node, list):
        return [_strip_titles(item) for item in node]
    return node


TICKET_JSON_SCHEMA: dict[str, Any] = _strip_titles(Ticket.model_json_schema())
