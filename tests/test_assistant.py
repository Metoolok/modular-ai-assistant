import asyncio
from pathlib import Path

import pytest

from core.brain import AssistantBrain
from core.data_manager import DataManager

APP = Path(__file__).resolve().parent.parent / "metoolok"


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.chdir(APP)
    for name in ("WEATHER_API_KEY", "NEWS_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return AssistantBrain(DataManager(str(tmp_path / "temp"), str(tmp_path / "context.json")))


def ask(brain, text):
    return asyncio.run(brain.process_input(text))


def test_all_skills_load(brain):
    assert set(brain.skill_objects) == {"fitness", "news", "pdf", "todo", "weather"}


def test_todo_add_list_clear(brain):
    assert "Buy milk" in ask(brain, "todo add: Buy milk")
    assert "1. Buy milk" in ask(brain, "todo list")
    ask(brain, "todo clear")
    assert "empty" in ask(brain, "todo list")


def test_memory_is_saved_to_disk(brain, tmp_path):
    ask(brain, "todo add: Buy milk")
    again = DataManager(str(tmp_path / "temp"), str(tmp_path / "context.json"))
    assert again.context_memory["todo_list"][0]["task"] == "Buy milk"


def test_missing_api_key_is_reported(brain):
    assert "API Key is missing" in ask(brain, "weather Adana")


def test_unknown_request(brain):
    assert "didn't understand" in ask(brain, "zzz")


def test_pdf_cleanup_keeps_lines(brain):
    pdf = brain.skill_objects["pdf"]
    text = pdf._fix_ocr_errors("1. Giriş\nBu   bir deneme satırıdır.\n2. Sonuç\nBitti.")
    assert pdf._detect_headers(text)[:1] == ["1. Giriş"]
    assert "Bu bir deneme" in text
