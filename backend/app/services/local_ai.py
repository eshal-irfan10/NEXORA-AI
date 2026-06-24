"""Local AI — web search + agent routing. No API key required."""

import asyncio
import re

from app.agents.crew_orchestrator import AGENT_LABELS, classify_query
from app.services.code_templates import match_code_template, wants_code
from app.services.web_search import search_web

_GREETINGS = re.compile(
    r"^(hi|hello|hey|good\s+(morning|evening|night)|howdy|greetings)[!.?\s]*$",
    re.I,
)

_SMALLTALK = {
    "how are you": "I'm doing great! Ask me anything — coding, general knowledge, news, or creative ideas.",
    "who are you": "I'm **Nexora AI** — your intelligent partner with specialized agents for Web Dev, Data Science, and Research.",
    "what can you do": "My agents can help with:\n- **Web Dev Agent** — React, Next.js, FastAPI\n- **Data Science Agent** — Pandas, ML, EDA\n- **Research Agent** — news, facts, comparisons\n- **Auto** — picks the best agent for you",
    "thank": "You're welcome! Feel free to ask anything else.",
}

_DEV_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "web": [
        (r"\breact\b", "React is a component-based UI library. Hooks: `useState`, `useEffect`. New project: `npx create-next-app@latest`."),
        (r"\bnext\.?js\b", "Next.js = React + routing + SSR. Create pages in the `app/` folder, run with `npm run dev`."),
        (r"\bfastapi\b", "FastAPI is a fast Python web framework:\n```python\nfrom fastapi import FastAPI\napp = FastAPI()\n```\nRun: `uvicorn main:app --reload`"),
        (r"\b(tailwind|css)\b", "Tailwind uses utility classes for styling — e.g. `className='flex gap-4 p-4 rounded-xl'`."),
    ],
    "data_science": [
        (r"\bpandas\b", "Pandas: `df = pd.read_csv('file.csv')`, `df.head()`, `df.describe()`, `df.groupby()`."),
        (r"\b(machine learning|ml)\b", "ML pipeline: data → clean → train/test split → model fit → evaluate → deploy."),
        (r"\b(csv|eda|dataset)\b", "EDA: shape check, nulls, distributions, correlations, visualizations."),
    ],
}

_AGENT_SEARCH_PREFIX = {
    "web": "web development programming ",
    "data_science": "data science machine learning python ",
    "research": "research facts ",
}

_AGENT_INTRO = {
    "web": "As your **Web Development Agent**, here's what I found:",
    "data_science": "As your **Data Science Agent**, here's what I found:",
    "research": "As your **Research Agent**, here's what I found:",
    "auto": "Here's what I found:",
}


def _resolve_agent(message: str, agent_type: str) -> str:
    return classify_query(message) if agent_type == "auto" else agent_type


def _normalize_query(message: str) -> str:
    q = message.strip()
    q = re.sub(r"^(what is|who is|tell me about|explain|define|search for|find)\s+", "", q, flags=re.I)
    return q.strip(" ?.!")


def _search_query(message: str, routed: str) -> str:
    base = _normalize_query(message) or message
    prefix = _AGENT_SEARCH_PREFIX.get(routed, "")
    return f"{prefix}{base}" if prefix else base


def _smalltalk(message: str) -> str | None:
    msg = message.lower().strip()
    if _GREETINGS.match(msg):
        return "Hello! Welcome to **Nexora AI**. Pick an agent from the sidebar or use **Auto** — how can I help?"
    for key, reply in _SMALLTALK.items():
        if key in msg:
            return reply
    return None


def _builtin_answer(message: str, routed: str) -> str | None:
    msg = message.lower()
    for pattern, answer in _DEV_PATTERNS.get(routed, []):
        if re.search(pattern, msg, re.I):
            return answer
    return None


def _synthesize_answer(message: str, results: list[dict], routed: str, label: str) -> str:
    primary = results[0]
    primary_text = primary.get("snippet", "").strip()
    primary_title = primary.get("title", "")
    primary_source = primary.get("source", "Web")

    lines = [f"### {AGENT_LABELS.get(routed, label)}", "", _AGENT_INTRO.get(routed, _AGENT_INTRO["auto"]), ""]

    if primary_text:
        if primary_source == "Wikipedia":
            lines.append(primary_text)
        else:
            lines.append(f"**{primary_title}** — {primary_text}" if primary_title else primary_text)
        lines.append("")
    elif primary_title:
        lines.append(f"**{primary_title}**")
        lines.append("")

    extras = [r for r in results[1:3] if r.get("snippet")]
    if extras:
        lines.append("**More details:**")
        for r in extras:
            snippet = r.get("snippet", "")[:280]
            if snippet:
                lines.append(f"- {snippet}")
        lines.append("")

    lines.append("**Sources:**")
    for r in results[:4]:
        title = r.get("title", "Link")
        url = r.get("url", "")
        src = r.get("source", "Web")
        if url:
            lines.append(f"- [{title}]({url}) ({src})")

    lines.append("")
    lines.append(f"*{label} · Live web search*")
    return "\n".join(lines)


async def generate_local_response(
    message: str,
    agent_type: str = "auto",
    context: str = "",
) -> tuple[str, str]:
    routed = _resolve_agent(message, agent_type)
    label = AGENT_LABELS.get(routed, AGENT_LABELS["auto"])

    chat = _smalltalk(message)
    if chat:
        return chat, label

    # Code requests → full templates (not useless web snippets)
    if wants_code(message):
        code = match_code_template(message)
        if code:
            return f"**{label}**\n\n{code}", label

    search_query = _search_query(message, routed)
    try:
        results = await asyncio.wait_for(search_web(search_query, max_results=3), timeout=8.0)
    except asyncio.TimeoutError:
        results = []

    if results:
        text = _synthesize_answer(message, results, routed, label)
        if context:
            text += f"\n\n---\n*Related from your history:* {context[:300]}..."
        return text, label

    builtin = _builtin_answer(message, routed)
    if builtin:
        return f"**{label}**\n\n{builtin}", label

    return (
        f"**{label}** could not find web results. Try a more specific question, for example:\n"
        f"- Web Dev: \"How to build a React component\"\n"
        f"- Data: \"Pandas groupby example\"\n"
        f"- Research: \"Latest AI news 2026\"\n\n"
        f"Your question: *{message}*"
    ), label


async def stream_local_response(message: str, agent_type: str, context: str, history: list[dict]):
    from app.services.stream_utils import stream_text_chunks

    routed = _resolve_agent(message, agent_type)
    label = AGENT_LABELS.get(routed, AGENT_LABELS["auto"])

    chat = _smalltalk(message)
    if chat:
        async for chunk in stream_text_chunks(chat, label):
            yield chunk
        return

    if wants_code(message):
        code = match_code_template(message)
        if code:
            async for chunk in stream_text_chunks(f"**{label}**\n\n{code}", label):
                yield chunk
            return

    builtin = _builtin_answer(message, routed)
    if builtin:
        async for chunk in stream_text_chunks(f"**{label}**\n\n{builtin}", label):
            yield chunk
        return

    yield f"*{label} · searching...*\n\n", label
    text, stream_label = await generate_local_response(message, agent_type, context)
    async for chunk in stream_text_chunks(text, stream_label):
        yield chunk
