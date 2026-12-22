from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class MeetingRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    text: str = Field(min_length=1, max_length=10000)
    meeting_date: date = Field(default_factory=date.today)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    assignee: str | None
    deadline: str | None


class MeetingResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    tasks: list[Task]