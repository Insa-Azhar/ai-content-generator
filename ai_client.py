"""OpenRouter API integration (via the official OpenAI SDK)."""
import json
import os
import re

import openai
from dotenv import load_dotenv
from openai import OpenAI

from json_handler import SCHEMAS, ContentError, parse_response, to_text
from prompts import CONTENT_TYPES, TONES, build_system_prompt, build_user_prompt

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "google/gemini-2.5-flash"
LIMITS = {"topic": 300, "audience": 200, "instructions": 2000}


def check_request(request: dict) -> dict:
    """Strip and validate the user's inputs."""
    clean = {key: value.strip() for key, value in request.items()}
    if clean["content_type"] not in CONTENT_TYPES or clean["tone"] not in TONES:
        raise ContentError("Choose a valid content type and tone.")
    if len(clean["topic"]) < 3:
        raise ContentError("Enter a topic of at least 3 characters.")
    if not clean["audience"]:
        raise ContentError("Enter a target audience.")
    for field, limit in LIMITS.items():
        if len(clean[field]) > limit:
            raise ContentError(f"Keep the {field} under {limit} characters.")
    return clean


def _api_message(error: openai.APIStatusError, model: str) -> str:
    code = error.status_code
    if code in (401, 403):
        return "OpenRouter rejected the API key. Check OPENROUTER_API_KEY in your .env file."
    if code == 402:
        return "Your OpenRouter account is out of credits. Add credits or choose a ':free' model."
    if code == 404:
        return (f"Model '{model}' is not available on OpenRouter. "
                "Change OPENROUTER_MODEL in your .env file.")
    if code == 429:
        return "OpenRouter rate limit or quota reached. Wait a minute, then try again."
    if code >= 500:
        return "OpenRouter is temporarily unavailable. Try again shortly."
    return f"OpenRouter request failed ({code}): {error.message}"


def _json_schema(model_class) -> dict:
    """Pydantic schema -> plain JSON Schema accepted by strict structured outputs.

    Inlines $ref/$defs, drops keywords some providers reject (titles, min lengths)
    and forbids extra properties. json_handler.validate() still enforces the rules.
    """
    schema = model_class.model_json_schema()
    definitions = schema.pop("$defs", {})

    def clean(node):
        if isinstance(node, list):
            return [clean(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return clean(definitions[node["$ref"].split("/")[-1]])
        node = {k: clean(v) for k, v in node.items()
                if k not in ("title", "minLength", "minItems", "default")}
        if node.get("type") == "object":
            node["additionalProperties"] = False
            node["required"] = list(node.get("properties", {}))
        return node

    return clean(schema)


def _extract_json(text: str | None) -> str | None:
    """Remove Markdown code fences or stray prose that some models wrap around JSON."""
    if not text:
        return text
    text = text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1)
    if not text.startswith("{") and "{" in text and "}" in text:
        text = text[text.index("{"): text.rindex("}") + 1]
    return text


def generate(request: dict, previous: dict | None = None) -> dict:
    """Generate validated content. Pass `previous` to get a different version."""
    request = check_request(request)
    content_type = request["content_type"]

    load_dotenv(override=True)
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ContentError("No API key found. Add OPENROUTER_API_KEY to your .env file.")
    model = os.getenv("OPENROUTER_MODEL", "").strip() or DEFAULT_MODEL

    schema = _json_schema(SCHEMAS[content_type])
    # The schema is also spelled out in the prompt, so models that ignore
    # `response_format` still know the exact structure to return.
    system_prompt = (
        build_system_prompt(content_type, request["tone"], request["audience"])
        + "\n\nJSON schema the response must match:\n" + json.dumps(schema)
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": build_user_prompt(
            request["topic"], request["instructions"],
            to_text(content_type, previous) if previous else "",
        )},
    ]
    # Strictest mode first; fall back if the chosen model/provider rejects it.
    response_formats = [
        {"type": "json_schema",
         "json_schema": {"name": content_type.lower().replace(" ", "_"),
                         "strict": True, "schema": schema}},
        {"type": "json_object"},
        None,
    ]

    try:
        with OpenAI(api_key=api_key, base_url=OPENROUTER_BASE_URL, timeout=90.0) as client:
            for index, response_format in enumerate(response_formats):
                options = {"response_format": response_format} if response_format else {}
                try:
                    response = client.chat.completions.create(
                        model=model, messages=messages, **options)
                    break
                except openai.BadRequestError:
                    if index == len(response_formats) - 1:
                        raise
    except openai.APIStatusError as error:
        raise ContentError(_api_message(error, model)) from error
    except openai.APITimeoutError as error:
        raise ContentError("OpenRouter took too long to respond. Try again.") from error
    except openai.APIConnectionError as error:
        raise ContentError("Could not reach OpenRouter. Check your internet connection.") from error
    except openai.OpenAIError as error:
        raise ContentError(f"OpenRouter request failed: {error}") from error

    choices = getattr(response, "choices", None)
    raw = choices[0].message.content if choices else None
    return parse_response(content_type, _extract_json(raw))
