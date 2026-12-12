"""Output schemas, JSON parsing/validation and TXT/JSON export."""
import json

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ContentError(Exception):
    """An error whose message is safe to show to the user."""


class Schema(BaseModel):
    # Every string must contain more than whitespace.
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)


class Section(Schema):
    heading: str
    body: str


class BlogPost(Schema):
    title: str
    introduction: str
    sections: list[Section] = Field(min_length=1)
    conclusion: str
    tags: list[str]


class Caption(Schema):
    text: str
    hashtags: list[str]


class SocialCaptions(Schema):
    captions: list[Caption] = Field(min_length=1)


class Email(Schema):
    subject: str
    greeting: str
    body: str
    closing: str
    signature: str


SCHEMAS = {
    "Blog Post": BlogPost,
    "Social Media Caption": SocialCaptions,
    "Professional Email": Email,
}


def validate(content_type: str, data: dict) -> dict:
    try:
        return SCHEMAS[content_type].model_validate(data).model_dump()
    except ValidationError as error:
        field = ".".join(str(part) for part in error.errors()[0]["loc"]) or "response"
        raise ContentError(f"Missing or invalid field: {field}.") from error


def parse_response(content_type: str, raw: str | None) -> dict:
    if not raw or not raw.strip():
        raise ContentError("The AI model returned an empty response. Try again or rephrase the topic.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ContentError("The AI model returned incomplete or invalid JSON. Try again.") from error
    return validate(content_type, data)


def to_text(content_type: str, data: dict) -> str:
    if content_type == "Blog Post":
        parts = [data["title"], data["introduction"]]
        parts += [f"{s['heading']}\n{s['body']}" for s in data["sections"]]
        parts.append(data["conclusion"])
        if data["tags"]:
            parts.append("Tags: " + ", ".join(data["tags"]))
    elif content_type == "Social Media Caption":
        parts = [
            f"Option {number}\n{c['text']}\n{' '.join(c['hashtags'])}".strip()
            for number, c in enumerate(data["captions"], 1)
        ]
    else:
        parts = [
            f"Subject: {data['subject']}", data["greeting"], data["body"],
            f"{data['closing']}\n{data['signature']}",
        ]
    return "\n\n".join(parts)


def to_json(content_type: str, request: dict, data: dict) -> str:
    export = {**request, "content_type": content_type, "content": data}
    return json.dumps(export, indent=2, ensure_ascii=False)
