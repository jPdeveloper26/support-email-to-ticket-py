# support-email-to-ticket-py

[![Tests](https://github.com/jPdeveloper26/support-email-to-ticket-py/actions/workflows/tests.yml/badge.svg)](https://github.com/jPdeveloper26/support-email-to-ticket-py/actions/workflows/tests.yml)

The Python version of [support-email-to-ticket](https://github.com/jPdeveloper26/support-email-to-ticket): a command-line tool that turns a raw customer support email into a structured, validated ticket using the Claude API.

> **How this was built:** Juan Mojica defined the problem and the ticket fields from his work in WordPress support, and asked for the same tool in Python to compare the two languages. Claude (Anthropic's AI model) wrote the code and tests, and Juan reviewed them.

```bash
ticket examples/checkout-down.txt
```

It prints a JSON ticket:

```json
{
  "category": "billing | bug | how_to | account_access | hosting_performance | security | feature_request | not_support",
  "urgency": "low | normal | high | critical",
  "site": "the domain mentioned in the email, or null",
  "summary": "one or two sentences an agent can read in five seconds",
  "suggested_reply": "a short first reply to the customer",
  "needs_human": true
}
```

## How it works

```
src/ticket_triage/
  ticket.py     Pydantic model for a ticket; also the JSON schema sent to the API
  prompt.py     system prompt, input checks, and the wrapper around the email
  classify.py   calls the API, validates the result, retries when it's invalid
  cli.py        reads a file or stdin, loads .env, prints the ticket
tests/          11 pytest tests with a fake client (no key or network needed)
examples/       fictional emails, including a prompt-injection attempt
```

The design is the same as the TypeScript version:

- **Forced, strict tool use.** One tool, `create_ticket`, with `strict: true` and `tool_choice` set to that tool, so the answer comes back as structured input that matches the schema.
- **One schema, two jobs.** The Pydantic model generates the JSON schema for the API and validates the response. An invalid response is retried once, then fails with the name of the field that was wrong.
- **Error handling.** Empty or oversized emails are rejected before any API call. The SDK retries rate limits and server errors. A refusal stops right away.
- **Prompt injection.** The email is wrapped in tags it can't close, and is treated as data. An email that tries to give instructions is flagged `needs_human`.

## TypeScript vs Python

| | TypeScript | Python |
|---|---|---|
| Schema and validation | Zod, `z.toJSONSchema()` | Pydantic, `model_json_schema()` |
| Typing | Checked by `tsc` before running | Type hints, checked at runtime by Pydantic |
| Fake client in tests | Object cast to the client type | Small class with a `create()` method |
| Packaging | `package.json`, runs `.ts` directly on Node 22.18+ | `pyproject.toml`, installs a `ticket` command |

The one Python-specific step: Pydantic adds a `title` to every field in the JSON schema, which the API doesn't need, so `ticket.py` strips them before sending.

## Running it

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest

cp .env.example .env               # then add your Anthropic API key
ticket examples/checkout-down.txt --usage
cat examples/spanish-billing.txt | ticket -
```

The default model is Claude Haiku, the cheapest option. Change it with `--model` or `ANTHROPIC_MODEL`.
