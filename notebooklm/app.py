from __future__ import annotations

import gradio as gr

from agent import run_research
from summarizer import summarize_sources


def _empty_state() -> dict:
    return {
        "topic": "",
        "sources": [],
        "approved_sources": [],
        "summary": "",
    }


def _format_sources_markdown(sources: list[dict[str, str]]) -> str:
    if not sources:
        return "No sources found yet."

    blocks: list[str] = []
    for idx, source in enumerate(sources, start=1):
        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        snippet = source.get("snippet", "")
        blocks.append(f"{idx}. **{title}**\n   - URL: {url}\n   - Snippet: {snippet}")

    return "\n\n".join(blocks)


def search_topic(topic: str, state: dict):
    topic = (topic or "").strip()
    if not topic:
        return (
            state,
            gr.update(choices=[], value=[]),
            "Please enter a topic first.",
            "",
            [{"role": "assistant", "content": "Enter a topic and click Search Sources."}],
        )

    try:
        sources = run_research(topic)
    except Exception as exc:
        err = str(exc)
        status = "Search failed. Check API keys/network, then try again."
        if "CERTIFICATE_VERIFY_FAILED" in err:
            status = "Search failed due to SSL certificate validation on this network. Configure trusted CA/corporate proxy, then retry."
        return (
            state,
            gr.update(choices=[], value=[]),
            "No sources found yet.",
            status,
            [{"role": "assistant", "content": f"{status}\n\nDetails: {err}"}],
        )
    choices = [
        f"{idx + 1}. {source['title']} | {source['url']}"
        for idx, source in enumerate(sources)
    ]

    state["topic"] = topic
    state["sources"] = sources
    state["approved_sources"] = []
    state["summary"] = ""

    msg = f"Found {len(sources)} sources. Select the sources you want to approve."
    chat = [
        {"role": "user", "content": f"Topic: {topic}"},
        {"role": "assistant", "content": msg},
    ]

    return (
        state,
        gr.update(choices=choices, value=[]),
        _format_sources_markdown(sources),
        "",
        chat,
    )


def approve_and_summarize(selected: list[str], state: dict):
    if not state.get("sources"):
        return state, "Search a topic first.", "", [{"role": "assistant", "content": "No sources available yet."}]

    selected = selected or []
    approved_indices: list[int] = []
    for item in selected:
        prefix = item.split(".", 1)[0].strip()
        try:
            idx = int(prefix) - 1
            if idx >= 0:
                approved_indices.append(idx)
        except ValueError:
            continue

    approved_sources = [
        state["sources"][i]
        for i in approved_indices
        if i < len(state["sources"])
    ]

    state["approved_sources"] = approved_sources

    if not approved_sources:
        state["summary"] = ""
        return (
            state,
            "No sources approved. Select at least one source.",
            "",
            [{"role": "assistant", "content": "No approved sources yet."}],
        )

    try:
        summary = summarize_sources(approved_sources)
    except Exception as exc:
        err = str(exc)
        status = "Summary generation failed. Check model access/network and try again."
        if "CERTIFICATE_VERIFY_FAILED" in err:
            status = "Summary failed due to SSL certificate validation on this network. Configure trusted CA/corporate proxy, then retry."
        return (
            state,
            status,
            "",
            [{"role": "assistant", "content": f"{status}\n\nDetails: {err}"}],
        )
    state["summary"] = summary

    status = f"Approved {len(approved_sources)} sources. Summary generated."
    chat = [
        {"role": "assistant", "content": status},
        {"role": "assistant", "content": summary},
    ]

    return state, status, summary, chat


with gr.Blocks(title="NotebookLM Lite") as demo:
    gr.Markdown("## NotebookLM Lite: Topic Research + HITL Source Approval")
    gr.Markdown(
        "Enter a topic, let the agent collect sources, then approve which sources should be used for synthesis."
    )

    state = gr.State(_empty_state())

    with gr.Row():
        topic_input = gr.Textbox(label="Topic", placeholder="e.g. Future of quantum-resistant cryptography", scale=4)
        search_btn = gr.Button("Search Sources", variant="primary", scale=1)

    source_choices = gr.CheckboxGroup(label="Approve Sources", choices=[])

    with gr.Row():
        approve_btn = gr.Button("Approve Selected + Summarize", variant="primary")

    status_box = gr.Textbox(label="Status", interactive=False)
    sources_md = gr.Markdown(label="Discovered Sources")
    summary_md = gr.Markdown(label="Initial Summary")
    chat_box = gr.Chatbot(label="Agent Activity")

    search_btn.click(
        fn=search_topic,
        inputs=[topic_input, state],
        outputs=[state, source_choices, sources_md, status_box, chat_box],
    )

    approve_btn.click(
        fn=approve_and_summarize,
        inputs=[source_choices, state],
        outputs=[state, status_box, summary_md, chat_box],
    )


if __name__ == "__main__":
    demo.launch()
