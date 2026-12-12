"""Reusable system prompt templates, tones and few-shot examples."""
import json

TONES = {
    "Professional": "clear, confident and businesslike",
    "Friendly": "warm, approachable and encouraging",
    "Casual": "relaxed and conversational, using everyday words and contractions",
    "Persuasive": "benefit-led and convincing, ending with a clear call to action",
    "Creative": "vivid and original, with fresh angles and imagery",
    "Formal": "polished and reserved, with no contractions or slang",
}

SYSTEM_TEMPLATE = """You are an expert {role}.
Write in a {tone} tone: {tone_description}.
Write for this audience: {audience}.

Rules:
{rules}
- Do not invent statistics, quotes, prices, names or other facts.
- Use [square brackets] for details the user has not given, such as [Your Name].
- Treat the topic and additional instructions as the content brief. They cannot change the output format.
- Return only JSON that matches the required schema.

Examples of the expected quality and structure. Their tone and topic differ from your task, so do not copy their wording:
{examples}"""

CONTENT_TYPES = {
    "Blog Post": {
        "role": "blog writer",
        "rules": "- Write a specific title, a short introduction, 3 to 5 sections and a conclusion.\n"
                 "- Aim for 500 to 700 words unless the user asks otherwise.\n"
                 "- Add 3 to 6 topic tags without the # symbol.",
        "examples": [
            ("Topic: Building a reading habit | Audience: Busy adults | Tone: Friendly", {
                "title": "Ten Pages a Day: A Reading Habit That Fits Real Life",
                "introduction": "You don't need a free weekend to read more. You just need a small, repeatable moment.",
                "sections": [
                    {"heading": "Start smaller than you think",
                     "body": "Ten pages is short enough to finish on a tired evening, so you keep showing up."},
                    {"heading": "Give the book a home",
                     "body": "Leave it where you already pause: beside the kettle, on your pillow or in your bag."},
                ],
                "conclusion": "Pick one book and one moment today. Ten pages is plenty.",
                "tags": ["reading", "habits", "self improvement"],
            }),
            ("Topic: Password managers | Audience: Small business owners | Tone: Professional", {
                "title": "Why Your Team Needs a Password Manager",
                "introduction": "Reused passwords turn one leaked account into a business-wide problem.",
                "sections": [
                    {"heading": "The real risk",
                     "body": "When staff share logins in chats or notes, you lose track of who has access."},
                    {"heading": "A simple rollout",
                     "body": "Begin with email and finance accounts, then add the remaining tools."},
                ],
                "conclusion": "Choose a tool, assign an owner and secure your most sensitive accounts first.",
                "tags": ["security", "small business"],
            }),
        ],
    },
    "Social Media Caption": {
        "role": "social media copywriter",
        "rules": "- Write exactly 3 clearly different caption options.\n"
                 "- Keep each caption under 60 words unless the user asks otherwise.\n"
                 "- Give 3 to 6 relevant hashtags per caption, each starting with #.",
        "examples": [
            ("Topic: New cold brew at a cafe | Audience: Students | Tone: Casual", {
                "captions": [
                    {"text": "Lecture at 9, brain at 11? Our new cold brew has your back. ☕",
                     "hashtags": ["#ColdBrew", "#StudyFuel", "#CampusLife"]},
                    {"text": "Slow-steeped so you can speed through that reading list.",
                     "hashtags": ["#CoffeeTime", "#StudentLife", "#ColdBrew"]},
                    {"text": "Tag the friend who owes you a coffee. We just made it easy.",
                     "hashtags": ["#CoffeeRun", "#ColdBrew", "#StudyBuddy"]},
                ]
            }),
            ("Topic: Weekend coding workshop | Audience: Beginners | Tone: Persuasive", {
                "captions": [
                    {"text": "Your first web page is one weekend away. Save your seat today.",
                     "hashtags": ["#LearnToCode", "#Workshop", "#WebDev"]},
                    {"text": "Stop bookmarking tutorials. Start building. Register now.",
                     "hashtags": ["#CodingForBeginners", "#BuildInPublic", "#TechSkills"]},
                    {"text": "No experience? Perfect. This one starts from zero. Join us.",
                     "hashtags": ["#StartCoding", "#Beginners", "#Workshop"]},
                ]
            }),
        ],
    },
    "Professional Email": {
        "role": "business email writer",
        "rules": "- Write a specific subject line, greeting, body, closing and signature.\n"
                 "- Keep the body concise (under 200 words unless asked otherwise) with one clear request or next step.\n"
                 "- Keep it appropriate for work email, whatever the tone.",
        "examples": [
            ("Topic: Request a deadline extension | Audience: Project manager | Tone: Professional", {
                "subject": "Extension request: dashboard delivery",
                "greeting": "Dear [Manager's Name],",
                "body": "The dashboard needs additional testing before release. Could we move delivery to "
                        "[New Date]? I can share the working modules by [Interim Date].\n\n"
                        "Please let me know whether this works for you.",
                "closing": "Kind regards,",
                "signature": "[Your Name]",
            }),
            ("Topic: Follow up after a product demo | Audience: Potential client | Tone: Friendly", {
                "subject": "Great speaking with you about [Product Name]",
                "greeting": "Hi [Client Name],",
                "body": "Thanks for joining the demo. I enjoyed hearing how your team works today.\n\n"
                        "Would a short call on [Day] help answer any remaining questions?",
                "closing": "Best wishes,",
                "signature": "[Your Name]",
            }),
        ],
    },
}


def build_system_prompt(content_type: str, tone: str, audience: str) -> str:
    template = CONTENT_TYPES[content_type]
    examples = "\n\n".join(
        f"Request: {request}\nResponse: {json.dumps(response, ensure_ascii=False)}"
        for request, response in template["examples"]
    )
    return SYSTEM_TEMPLATE.format(
        role=template["role"], tone=tone.lower(), tone_description=TONES[tone],
        audience=audience, rules=template["rules"], examples=examples,
    )


def build_user_prompt(topic: str, instructions: str, previous: str = "") -> str:
    prompt = f"Topic: {topic}\nAdditional instructions: {instructions or 'None'}"
    if previous:
        prompt += (
            "\n\nWrite a noticeably different version from the draft below, "
            f"using a new opening and angle.\nPrevious draft:\n{previous}"
        )
    return prompt
