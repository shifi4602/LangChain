import os
from typing import Any

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from prompts import SUMMARY_SYSTEM_PROMPT


load_dotenv()


def _format_sources_for_prompt(sources: list[dict[str, str]]) -> str:
    lines: list[str] = []
    for idx, source in enumerate(sources, start=1):
        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        snippet = source.get("snippet", "")
        lines.append(f"{idx}. {title}\nURL: {url}\nSnippet: {snippet}")
    return "\n\n".join(lines)


def summarize_sources(sources: list[dict[str, str]]) -> str:
    if not sources:
        return "No approved sources were provided."

    formatted_sources = _format_sources_for_prompt(sources)

    try:
        model_name = os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022")
        llm = ChatAnthropic(model=model_name, temperature=0)

        messages: list[Any] = [
            SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
            HumanMessage(content=f"Approved sources:\n\n{formatted_sources}"),
        ]

        response = llm.invoke(messages)
        return str(response.content)
    except Exception:
        # Deterministic local fallback when model access is unavailable.
        top = sources[:5]
        lines: list[str] = [
            "Overall summary:",
            "Collected sources cover key background material and practical references for the selected topic.",
            "",
            "Key insights:",
        ]
        for src in top:
            title = src.get("title", "Untitled source")
            snippet = src.get("snippet", "").strip() or "No snippet available."
            lines.append(f"- {title}: {snippet[:220]}")

        lines.append("")
        lines.append("Source highlights:")
        for src in top:
            title = src.get("title", "Untitled source")
            url = src.get("url", "")
            lines.append(f"- {title} | {url}")

        return "\n".join(lines)
