"""Streamlit interface. Run with: streamlit run app.py"""
import html
import json
import re

import streamlit as st

from ai_client import LIMITS, generate
from json_handler import ContentError, to_json, to_text, validate
from prompts import CONTENT_TYPES, TONES

st.set_page_config(page_title="AI Content Generator", page_icon="✍️", layout="wide")

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
# Colours are derived from `currentColor`, so cards adapt to light and dark themes.
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,400;6..72,600&display=swap');

:root {
  --cg-accent: #0B7A6C;
  --cg-accent-text: color-mix(in srgb, #0B7A6C 70%, currentColor);
  --cg-line: color-mix(in srgb, currentColor 14%, transparent);
  --cg-soft: color-mix(in srgb, currentColor 4%, transparent);
  --cg-radius: 14px;
  --cg-serif: "Newsreader", Georgia, "Times New Roman", serif;
  --cg-sans: "DM Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
}

/* Typography and page spacing */
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp [data-baseweb="select"] { font-family: var(--cg-sans); }
/* Streamlit Cloud draws a fixed ~3.75rem header over the page, so leave room beneath it. */
.stMainBlockContainer, .block-container { max-width: 1120px; padding-top: calc(3.75rem + 1.5rem); padding-bottom: 4rem; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
/* Hide the empty element that holds this <style> block so it adds no gap. */
div[data-testid="stElementContainer"]:has(style) { display: none; }

/* Header */
.cg-hero { margin: 0 0 1.75rem; }
.cg-title { font-family: var(--cg-serif); font-size: 2.6rem; font-weight: 600;
  letter-spacing: -0.02em; line-height: 1.1; }
.cg-subtitle { margin-top: .55rem; opacity: .7; font-size: 1.05rem; max-width: 40rem; line-height: 1.5; }

/* Sidebar */
section[data-testid="stSidebar"] .cg-side-title { font-size: 1.25rem; font-weight: 700; }
section[data-testid="stSidebar"] .cg-side-sub { margin: .2rem 0 1rem; opacity: .65; font-size: .92rem; line-height: 1.45; }
[data-testid="stSidebar"] [data-testid="stForm"] { border: none; padding: 0; }

/* Buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  min-height: 2.6rem; transition: border-color .15s ease, background-color .15s ease, box-shadow .15s ease; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--cg-accent); }
.cg-btn { width: 100%; min-height: 2.6rem; padding: .4rem .9rem; border-radius: .6rem;
  border: 1px solid var(--cg-line); background: transparent; color: inherit; font: inherit;
  font-size: .875rem; cursor: pointer; transition: border-color .15s ease, color .15s ease; }
.cg-btn:hover { border-color: var(--cg-accent); color: var(--cg-accent-text); }
.cg-chip { padding: .2rem .75rem; border-radius: 999px; border: 1px solid var(--cg-line);
  background: transparent; color: inherit; font: inherit; font-size: .82rem; cursor: pointer; opacity: .8;
  transition: border-color .15s ease, opacity .15s ease; white-space: nowrap; }
.cg-chip:hover { opacity: 1; border-color: var(--cg-accent); }
.cg-btn:focus-visible, .cg-chip:focus-visible { outline: 2px solid var(--cg-accent); outline-offset: 2px; }

/* Action toolbar */
.st-key-toolbar { border: 1px solid var(--cg-line); border-radius: var(--cg-radius); padding: .6rem; }

/* Metadata badges */
.cg-badges { display: flex; flex-wrap: wrap; gap: .5rem; }
.cg-badge { display: inline-flex; align-items: center; gap: .45rem; padding: .3rem .8rem;
  border-radius: 999px; font-size: .85rem; border: 1px solid var(--cg-line); background: var(--cg-soft); }
.cg-badge .cg-k { opacity: .6; }
.cg-badge.main { font-weight: 600; background: color-mix(in srgb, var(--cg-accent) 14%, transparent);
  border-color: color-mix(in srgb, var(--cg-accent) 45%, transparent); }

/* Cards */
.cg-card { border: 1px solid var(--cg-line); background: var(--cg-soft); border-radius: var(--cg-radius);
  padding: 1.3rem 1.5rem; transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease; }
.cg-card:hover { transform: translateY(-1px); border-color: color-mix(in srgb, var(--cg-accent) 55%, transparent);
  box-shadow: 0 8px 22px -16px var(--cg-accent); }
.cg-card-head { display: flex; justify-content: space-between; align-items: center; gap: .75rem; margin-bottom: .7rem; }
.cg-label { font-size: .85rem; font-weight: 600; opacity: .65; }
.cg-prose { max-width: 70ch; }
.cg-text { font-family: var(--cg-serif); font-size: 1.1rem; line-height: 1.7; }
.cg-post-title { font-family: var(--cg-serif); font-size: 2rem; font-weight: 600; letter-spacing: -0.015em; line-height: 1.2; }
.cg-lead { margin-top: .8rem; font-family: var(--cg-serif); font-size: 1.15rem; line-height: 1.7; opacity: .88; }
.cg-h { font-family: var(--cg-serif); font-size: 1.3rem; font-weight: 600; line-height: 1.3; }
.cg-callout { border-left: 3px solid var(--cg-accent); }
.cg-tags { display: flex; flex-wrap: wrap; gap: .45rem; }
.cg-tag { padding: .15rem .7rem; border-radius: 999px; border: 1px solid var(--cg-line);
  background: var(--cg-soft); font-size: .85rem; }

/* Social caption cards */
.cg-caption-text { font-size: 1.02rem; line-height: 1.6; }
.cg-hashtags { margin-top: .8rem; color: var(--cg-accent-text); line-height: 1.6; }

/* Email preview */
.cg-mail-row { display: flex; gap: .6rem; align-items: baseline; padding-bottom: .9rem;
  margin-bottom: 1rem; border-bottom: 1px solid var(--cg-line); }
.cg-mail-key { opacity: .6; font-size: .9rem; }
.cg-mail-subject { font-weight: 600; font-size: 1.1rem; }
.cg-mail p { margin: 0 0 1rem; }

/* Edit form */
[data-testid="stMain"] [data-testid="stForm"] { border: 1px solid var(--cg-line);
  border-radius: var(--cg-radius); padding: 1.4rem; background: var(--cg-soft); }
.cg-section-title { font-family: var(--cg-serif); font-size: 1.5rem; font-weight: 600; }
.cg-muted { opacity: .65; margin: .2rem 0 1rem; }

/* Empty state */
.cg-empty { border: 1px dashed var(--cg-line); border-radius: var(--cg-radius); padding: 2rem 2.2rem; }
.cg-empty-title { font-family: var(--cg-serif); font-size: 1.6rem; font-weight: 600; }
.cg-steps { margin: 1rem 0 0; padding-left: 1.25rem; line-height: 1.9; opacity: .85; }

@media (prefers-reduced-motion: reduce) {
  .cg-card, .cg-btn, .cg-chip { transition: none; }
  .cg-card:hover { transform: none; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def run_generation(request: dict, previous: dict | None = None) -> None:
    try:
        with st.spinner("Writing your content..."):
            data = generate(request, previous)
    except ContentError as error:
        st.error(str(error))
        return
    st.session_state.result = {"request": request, "data": data}
    st.session_state.version = st.session_state.get("version", 0) + 1
    st.session_state.editing = False


def fix_breaks(value):
    """Turn literal backslash-n sequences (and \\r\\n, \\t) in generated text into real whitespace."""
    if isinstance(value, str):
        return (value.replace("\r\n", "\n").replace("\\r\\n", "\n")
                .replace("\\n", "\n").replace("\\r", "\n").replace("\\t", " "))
    if isinstance(value, list):
        return [fix_breaks(item) for item in value]
    if isinstance(value, dict):
        return {key: fix_breaks(item) for key, item in value.items()}
    return value


def esc(text) -> str:
    """Escape HTML so generated text is shown exactly as written, with real line breaks."""
    return html.escape(str(text), quote=True).replace("\n", "<br>")


def render(markup: str) -> None:
    st.html(markup, unsafe_allow_javascript=True)


def copy_snippet(text: str, uid: str, label: str = "Copy", css: str = "cg-chip") -> str:
    """Return a copy-to-clipboard button as an HTML string."""
    # json.dumps makes a safe JS string; escaping "<" prevents closing the script tag.
    safe_text = json.dumps(text).replace("<", "\\u003c")
    return (
        f'<button id="{uid}" class="{css}" type="button">{label}</button>'
        f'<script>(() => {{ const b = document.getElementById("{uid}"); if (!b) return; '
        f'b.textContent = "{label}"; '
        f'b.onclick = () => navigator.clipboard.writeText({safe_text})'
        f'.then(() => {{ b.textContent = "Copied"; setTimeout(() => {{ b.textContent = "{label}"; }}, 1600); }})'
        f'.catch(() => {{ b.textContent = "Copy blocked"; }}); }})();</script>'
    )


def badges(kind: str, request: dict, text: str) -> str:
    audience = request.get("audience") or "General audience"
    words = len(text.split())
    return (
        '<div class="cg-badges">'
        f'<span class="cg-badge main">{esc(kind)}</span>'
        f'<span class="cg-badge"><span class="cg-k">Tone</span>{esc(request["tone"])}</span>'
        f'<span class="cg-badge"><span class="cg-k">Audience</span>{esc(audience)}</span>'
        f'<span class="cg-badge"><span class="cg-k">Length</span>{words} words</span>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# Content views
# ---------------------------------------------------------------------------
def show_blog(data: dict, version: int) -> None:
    render(
        '<div class="cg-card"><div class="cg-prose">'
        f'<div class="cg-post-title">{esc(data["title"])}</div>'
        f'<div class="cg-lead">{esc(data["introduction"])}</div>'
        "</div></div>"
    )
    for number, section in enumerate(data["sections"], 1):
        chip = copy_snippet(f"{section['heading']}\n{section['body']}", f"cg-copy-{version}-s{number}")
        render(
            '<div class="cg-card">'
            f'<div class="cg-card-head"><span class="cg-h">{esc(section["heading"])}</span>{chip}</div>'
            f'<div class="cg-prose cg-text">{esc(section["body"])}</div></div>'
        )
    render(
        '<div class="cg-card cg-callout"><div class="cg-prose">'
        '<div class="cg-label" style="margin-bottom:.5rem">Conclusion</div>'
        f'<div class="cg-text">{esc(data["conclusion"])}</div></div></div>'
    )
    if data["tags"]:
        tags = "".join(f'<span class="cg-tag">{esc(tag)}</span>' for tag in data["tags"])
        render(f'<div class="cg-tags">{tags}</div>')


def show_captions(data: dict, version: int) -> None:
    captions = data["captions"]
    for start in range(0, len(captions), 3):
        columns = st.columns(3)
        for offset, caption in enumerate(captions[start:start + 3]):
            number = start + offset + 1
            hashtags = " ".join(caption["hashtags"])
            chip = copy_snippet(f"{caption['text']}\n\n{hashtags}".strip(), f"cg-copy-{version}-c{number}")
            with columns[offset]:
                render(
                    '<div class="cg-card">'
                    f'<div class="cg-card-head"><span class="cg-label">Option {number}</span>{chip}</div>'
                    f'<div class="cg-caption-text">{esc(caption["text"])}</div>'
                    f'<div class="cg-hashtags">{esc(hashtags)}</div></div>'
                )


def show_email(data: dict) -> None:
    closing = f'{esc(data["closing"])}<br>{esc(data["signature"])}'
    render(
        '<div class="cg-card cg-mail"><div class="cg-prose">'
        '<div class="cg-mail-row"><span class="cg-mail-key">Subject</span>'
        f'<span class="cg-mail-subject">{esc(data["subject"])}</span></div>'
        '<div class="cg-text">'
        f'<p>{esc(data["greeting"])}</p><p>{esc(data["body"])}</p><p>{closing}</p>'
        "</div></div></div>"
    )


def show_content(content_type: str, data: dict, version: int) -> None:
    if content_type == "Blog Post":
        show_blog(data, version)
    elif content_type == "Social Media Caption":
        show_captions(data, version)
    else:
        show_email(data)


def edit_fields(value, key: str, name: str = ""):
    """Build inputs matching the content structure and return the edited copy."""
    label = name.replace("_", " ").capitalize()
    if isinstance(value, dict):
        return {k: edit_fields(v, f"{key}.{k}", k) for k, v in value.items()}
    if name in ("tags", "hashtags"):
        separator = ", " if name == "tags" else " "
        text = st.text_input(label, separator.join(value), key=key)
        pattern = "," if name == "tags" else r"[,\s]+"
        return [item.strip() for item in re.split(pattern, text) if item.strip()]
    if isinstance(value, list):
        items = []
        for number, item in enumerate(value, 1):
            st.markdown(f"**{name.rstrip('s').capitalize()} {number}**")
            items.append(edit_fields(item, f"{key}.{number}"))
        return items
    if name in ("introduction", "body", "conclusion", "text"):
        return st.text_area(label, value, height=140, key=key)
    return st.text_input(label, value, key=key)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="cg-hero">'
    '<div class="cg-title" role="heading" aria-level="1">AI Content Generator</div>'
    '<div class="cg-subtitle">Turn a short brief into a blog post, social captions or a work email. '
    "Edit the draft, copy it or download it.</div></div>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        '<div class="cg-side-title">Your brief</div>'
        '<div class="cg-side-sub">Tell us what to write and who it is for.</div>',
        unsafe_allow_html=True,
    )
    content_type = st.selectbox("Content type", list(CONTENT_TYPES))
    tone = st.selectbox("Writing tone", list(TONES))
    with st.form("brief", border=False):
        topic = st.text_input("Topic", max_chars=LIMITS["topic"],
                              placeholder="e.g. Launching our new mobile app")
        audience = st.text_input("Target audience", max_chars=LIMITS["audience"],
                                 placeholder="e.g. University students")
        instructions = st.text_area("Additional instructions (optional)",
                                    max_chars=LIMITS["instructions"],
                                    placeholder="Length, key points, call to action...")
        submitted = st.form_submit_button("Generate", type="primary", width="stretch",
                                          icon=":material/auto_awesome:")

if submitted:
    run_generation({"content_type": content_type, "tone": tone, "topic": topic,
                    "audience": audience, "instructions": instructions})

result = st.session_state.get("result")
if not result:
    st.markdown(
        '<div class="cg-empty">'
        '<div class="cg-empty-title">Your draft will appear here</div>'
        '<ol class="cg-steps">'
        "<li>Choose a content type and tone in the sidebar.</li>"
        "<li>Enter your topic and target audience.</li>"
        "<li>Select Generate.</li></ol></div>",
        unsafe_allow_html=True,
    )
    st.stop()

request = result["request"]
data = result["data"] = fix_breaks(result["data"])
kind, version = request["content_type"], st.session_state.version
text = to_text(kind, data)

render(badges(kind, request, text))

if st.session_state.editing:
    st.markdown(
        '<div class="cg-section-title">Edit your content</div>'
        '<div class="cg-muted">Changes are checked when you save.</div>',
        unsafe_allow_html=True,
    )
    with st.form(f"edit-{version}"):
        edited = edit_fields(data, f"v{version}")
        left, right = st.columns(2)
        save = left.form_submit_button("Save changes", type="primary", width="stretch")
        cancel = right.form_submit_button("Cancel", width="stretch")
    if save:
        try:
            result["data"] = validate(kind, edited)
        except ContentError as error:
            st.error(str(error))
        else:
            st.session_state.editing = False
            st.session_state.version += 1
            st.rerun()
    if cancel:
        st.session_state.editing = False
        st.session_state.version += 1
        st.rerun()
else:
    with st.container(key="toolbar"):
        columns = st.columns(5)
        if columns[0].button("Edit", width="stretch", icon=":material/edit:"):
            st.session_state.editing = True
            st.rerun()
        regenerate = columns[1].button("Regenerate", width="stretch", icon=":material/refresh:",
                                       help="Uses the same brief. Replaces this draft and any edits.")
        with columns[2]:
            render(copy_snippet(text, f"cg-copy-{version}-all", "Copy", "cg-btn"))
        file_name = kind.lower().replace(" ", "_")
        columns[3].download_button("Download TXT", text, f"{file_name}.txt", "text/plain",
                                   width="stretch", on_click="ignore",
                                   icon=":material/download:")
        columns[4].download_button("Download JSON", to_json(kind, request, data),
                                   f"{file_name}.json", "application/json",
                                   width="stretch", on_click="ignore",
                                   icon=":material/download:")
    if regenerate:
        previous_version = st.session_state.version
        run_generation(request, previous=data)
        if st.session_state.version != previous_version:
            st.rerun()
    show_content(kind, data, version)
