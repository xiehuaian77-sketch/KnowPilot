"""RAG retrieval and agent tool-calling without a live LLM or database."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pydantic_ai.models.test import TestModel

from app.agents.assistant import AssistantAgent
from app.agents.tools.rag_tool import _format_results, search_knowledge_base
from app.core.runtime_config import ModelConfigUpdate, snapshot, update_model_config


def test_format_results_includes_citation_markers():
    results = [
        SimpleNamespace(
            content="KnowPilot stores uploaded documents.",
            score=0.91,
            metadata={
                "filename": "handbook.md",
                "page_num": 2,
                "chunk_num": 1,
                "collection": "docs",
            },
        )
    ]
    text = _format_results(results)
    assert "[1]" in text
    assert "handbook.md" in text
    assert "page 2" in text
    assert "KnowPilot stores uploaded documents." in text


def test_format_results_empty():
    assert "No relevant documents" in _format_results([])


@pytest.mark.anyio
async def test_search_knowledge_base_uses_retrieval_service(monkeypatch):
    class _Service:
        async def retrieve(self, **kwargs):
            assert kwargs["query"] == "what is knowpilot"
            assert kwargs["limit"] == 3
            return [
                SimpleNamespace(
                    content="Answers cite the source file.",
                    score=0.8,
                    metadata={"filename": "guide.txt", "collection": "docs"},
                )
            ]

    monkeypatch.setattr(
        "app.agents.tools.rag_tool.get_retrieval_service",
        lambda: _Service(),
    )
    text = await search_knowledge_base("what is knowpilot", top_k=3)
    assert "guide.txt" in text
    assert "[1]" in text


@pytest.mark.anyio
async def test_agent_calls_rag_tool_with_mocked_llm(monkeypatch):
    async def fake_search(query: str, top_k: int = 5, **_kwargs):
        assert isinstance(query, str) and query
        return "[1] Source: policy.md (score: 0.880)\nRefunds are described in policy.md section 3."

    monkeypatch.setattr("app.agents.assistant.search_knowledge_base", fake_search)

    def fake_model(_name: str) -> TestModel:
        return TestModel(
            call_tools=["search_documents"],
            custom_output_text="See [1] in policy.md.",
        )

    with patch("app.agents.assistant._build_model", fake_model):
        agent = AssistantAgent(model_name="test-model")
        output, events, _deps = await agent.run("Where is the refund policy?")

    assert "policy.md" in output
    names = [getattr(event, "tool_name", None) for event in events]
    assert "search_documents" in names


def test_model_config_snapshot_hides_secrets(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.runtime_config._path", lambda: tmp_path / "runtime.json")
    monkeypatch.setattr("app.core.config.settings.TAVILY_API_KEY", "super-secret")
    monkeypatch.setattr("app.core.config.settings.OPENAI_COMPATIBLE_API_KEY", "sk-live")
    view = snapshot()
    assert view["tavily_configured"] is True
    blob = str(view)
    assert "super-secret" not in blob
    assert "sk-live" not in blob


def test_model_config_update_persists_non_secrets(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.runtime_config._path", lambda: tmp_path / "runtime.json")
    saved = update_model_config(
        ModelConfigUpdate(
            ai_model="qwen2.5", base_url="http://localhost:11434/v1", web_search_enabled=False
        )
    )
    assert saved["ai_model"] == "qwen2.5"
    assert saved["base_url"] == "http://localhost:11434/v1"
    assert "api_key" not in saved
