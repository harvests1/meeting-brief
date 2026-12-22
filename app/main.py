from pathlib import Path

import groq
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from app.schemas import MeetingRequest, MeetingResponse
from app.services import ConfigurationError, InvalidModelResponse, summarize_text

app = FastAPI(title="Meeting Brief")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/summarize", response_model=MeetingResponse)
def summarize_meeting(request: MeetingRequest):
    try:
        return summarize_text(request.text, request.meeting_date)

    except ConfigurationError:
        raise HTTPException(
            status_code=503,
            detail="Сервис временно недоступен."
        )

    except groq.RateLimitError:
        raise HTTPException(
            status_code=429,
            detail="Превышен лимит запросов. Попробуйте позже."
        )

    except groq.APITimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Время ожидания ответа истекло."
        )

    except (ValidationError, InvalidModelResponse):
        raise HTTPException(
            status_code=502,
            detail="Не удалось обработать ответ модели."
        )

    except groq.APIError as error:
        print("Groq error:", type(error).__name__)
        print("Status code:", getattr(error, "status_code", None))
        print("Error message:", str(error))

        raise HTTPException(
            status_code=502,
            detail="Ошибка сервиса обработки текста."
    )