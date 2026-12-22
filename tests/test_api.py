from datetime import date

import groq
import httpx
import pytest
from fastapi.testclient import TestClient

from app import main
from app.schemas import MeetingResponse, Task
from app.services import build_calendar

client = TestClient(main.app)


def test_health_check():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_summarize_success(monkeypatch):
    def fake_summarize(text, meeting_date):
        assert text == "Аня подготовит макет."
        assert meeting_date == date.today()

        return MeetingResponse(
            summary="Обсудили подготовку макета.",
            tasks=[
                Task(
                    description="Подготовить макет",
                    assignee="Аня",
                    deadline=None
                )
            ]
        )

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json={"text": "Аня подготовит макет.", "meeting_date": date.today().isoformat()}
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["assignee"] == "Аня"
    assert data["tasks"][0]["deadline"] is None


def test_no_tasks(monkeypatch):
    def fake_summarize(text, meeting_date):
        assert meeting_date == date.today()
        return MeetingResponse(
            summary="Команда обсудила результаты.",
            tasks=[]
        )

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json={"text": "Обсудили результаты.", "meeting_date": date.today().isoformat()}
    )

    assert response.status_code == 200
    assert response.json()["tasks"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {"text": ""},
        {"text": "   "},
        {"text": 123},
        {},
        {"text": "a" * 10001},
        {"text": "Встреча", "extra": True},
        {"text": "Встреча", "meeting_date": "2026-02-31"}
    ]
)
def test_invalid_input(payload, monkeypatch):
    def fake_summarize(text, meeting_date):
        pytest.fail("Модель не должна вызываться")

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json=payload
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "error, expected_status",
    [
        (main.ConfigurationError(), 503),
        (main.InvalidModelResponse(), 502)
    ]
)
def test_service_errors(
    monkeypatch,
    error,
    expected_status
):
    def fake_summarize(text, meeting_date):
        raise error

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json={"text": "Текст встречи", "meeting_date": date.today().isoformat()}
    )

    assert response.status_code == expected_status
@pytest.mark.parametrize(
    "path, content_type",
    [
        ("/", "text/html"),
        ("/static/styles.css", "text/css"),
        ("/static/script.js", "javascript"),
        ("/static/favicon.svg", "image/svg+xml")
    ]
)
def test_frontend_files(path, content_type):
    response = client.get(path)

    assert response.status_code == 200
    assert content_type in response.headers["content-type"]
    assert response.content

@pytest.mark.parametrize(
    "error_type, expected_status",
    [
        ("rate_limit", 429),
        ("timeout", 504),
        ("connection", 502)
    ]
)
def test_groq_errors(
    monkeypatch,
    error_type,
    expected_status
):
    request = httpx.Request(
        "POST",
        "https://api.groq.com/openai/v1/chat/completions"
    )

    errors = {
        "rate_limit": groq.RateLimitError(
            "Rate limit exceeded",
            response=httpx.Response(
                429,
                request=request
            ),
            body=None
        ),
        "timeout": groq.APITimeoutError(
            request=request
        ),
        "connection": groq.APIConnectionError(
            request=request
        )
    }

    def fake_summarize(text, meeting_date):
        raise errors[error_type]

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json={"text": "Текст встречи", "meeting_date": date.today().isoformat()}
    )

    assert response.status_code == expected_status
    assert isinstance(response.json()["detail"], str)    

def test_meeting_date(monkeypatch):
    def fake_summarize(text, meeting_date):
        assert meeting_date == date(2026, 12, 21)

        return MeetingResponse(
            summary="Тестовое резюме.",
            tasks=[]
        )

    monkeypatch.setattr(
        main,
        "summarize_text",
        fake_summarize
    )

    response = client.post(
        "/api/summarize",
        json={
            "text": "Обсудили подготовку отчёта.",
            "meeting_date": "2026-12-21"
        }
    )

    assert response.status_code == 200


def test_calendar():
    calendar = build_calendar(date(2026, 12, 21))

    assert "2026-12-21 — понедельник" in calendar
    assert "2026-12-25 — пятница" in calendar   

def test_home_head():
    response = client.head("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.content == b""