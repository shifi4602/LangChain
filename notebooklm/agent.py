import json
import os
import re
from typing import Any
from urllib.parse import quote_plus

import requests
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic

from prompts import SEARCH_SYSTEM_PROMPT
from tools import build_search_tool


load_dotenv()


def _extract_json_array(text: str) -> list[dict[str, str]]:
    # Accepts agent output that may include extra text and extracts the first JSON array.
    text = text.strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return _normalize_sources(parsed)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\[(.|\n|\r)*\]", text)
    if not match:
        return []

    try:
        parsed = json.loads(match.group(0))
        if isinstance(parsed, list):
            return _normalize_sources(parsed)
    except json.JSONDecodeError:
        return []

    return []


def _normalize_sources(items: list[Any]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for item in items:
        if not isinstance(item, dict):
            continue

        title = str(item.get("title", "")).strip()
        url = str(item.get("url", "")).strip()
        snippet = str(item.get("snippet", "")).strip()

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)
        normalized.append(
            {
                "title": title or "Untitled source",
                "url": url,
                "snippet": snippet,
            }
        )

    return normalized[:12]


def _extract_output_text(result: dict[str, Any]) -> str:
    messages = result.get("messages")
    if isinstance(messages, list) and messages:
        last = messages[-1]
        content = getattr(last, "content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(str(item.get("text", "")))
            return "\n".join(parts)
    return str(result)


def build_agent():
    model_name = os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022")
    llm = ChatAnthropic(model=model_name, temperature=0)

    tools = [build_search_tool()]
    return create_agent(model=llm, tools=tools, system_prompt=SEARCH_SYSTEM_PROMPT)


def _expand_queries(topic: str) -> list[str]:
    base = topic.strip()
    return [
        base,
        f"{base} beginner guide",
        f"{base} roadmap",
        f"{base} best practices",
    ]


def _search_tavily_direct(topic: str) -> list[dict[str, str]]:
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("TAVILY_API_KEY is missing")

    insecure_ssl = os.getenv("TAVILY_INSECURE_SSL", "false").strip().lower() == "true"
    verify_ssl = not insecure_ssl

    headers = {"Content-Type": "application/json"}
    raw_results: list[dict[str, Any]] = []

    for query in _expand_queries(topic):
        payload = {
            "api_key": api_key,
            "query": query,
            "max_results": 5,
            "search_depth": "advanced",
        }
        response = requests.post(
            "https://api.tavily.com/search",
            headers=headers,
            json=payload,
            timeout=45,
            verify=verify_ssl,
        )
        response.raise_for_status()
        data = response.json()
        results = data.get("results", [])
        if isinstance(results, list):
            for item in results:
                if isinstance(item, dict):
                    raw_results.append(item)

    transformed: list[dict[str, str]] = []
    for item in raw_results:
        transformed.append(
            {
                "title": str(item.get("title", "")).strip(),
                "url": str(item.get("url", "")).strip(),
                "snippet": str(item.get("content", "")).strip(),
            }
        )

    return _normalize_sources(transformed)


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _search_wikipedia(topic: str) -> list[dict[str, str]]:
    headers = {"User-Agent": "NotebookLMLite/1.0 (local app)"}
    collected: list[dict[str, str]] = []

    for query in _expand_queries(topic):
        url = (
            "https://en.wikipedia.org/w/api.php"
            f"?action=query&list=search&srsearch={quote_plus(query)}&format=json&srlimit=5"
        )
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        response.raise_for_status()
        payload = response.json()
        results = payload.get("query", {}).get("search", [])

        for item in results:
            if not isinstance(item, dict):
                continue

            title = str(item.get("title", "")).strip()
            if not title:
                continue

            page_url = f"https://en.wikipedia.org/wiki/{quote_plus(title.replace(' ', '_'))}"
            snippet = _strip_html(str(item.get("snippet", "")))
            collected.append({"title": title, "url": page_url, "snippet": snippet})

    return _normalize_sources(collected)


def run_research(topic: str) -> list[dict[str, str]]:
    prompt_input = f"User topic: {topic}\nReturn only JSON array as specified."

    try:
        agent = build_agent()
        result = agent.invoke(
            {
                "messages": [
                    {"role": "user", "content": prompt_input},
                ]
            }
        )
        output_text = _extract_output_text(result)
        sources = _extract_json_array(output_text)
        if sources:
            return sources
    except Exception:
        # Fallback below handles environments where model/tool calls may fail.
        pass

    try:
        return _search_tavily_direct(topic)
    except Exception:
        return _search_wikipedia(topic)


if __name__ == "__main__":
    sample_topic = "How retrieval-augmented generation is used in enterprise support"
    sources = run_research(sample_topic)
    print(json.dumps(sources, indent=2, ensure_ascii=True))
