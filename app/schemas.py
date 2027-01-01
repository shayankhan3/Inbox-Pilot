from datetime import datetime, date
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

Category = Literal["Work", "Personal", "Meetings", "Urgent", "Updates", "Newsletter", "Spam", "Other"]
Priority = Literal["High", "Medium", "Low"]

class EmailInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email_id: str = Field(min_length=1, max_length=256)
    sender: str = Field(default="", max_length=512)
    subject: str = Field(default="", max_length=512)
    body: str = Field(default="", max_length=20000)
    received_at: datetime | None = None
    source: Literal["gmail", "synthetic"] = "synthetic"

class Classification(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    category: Category
    summary: str = Field(min_length=1, max_length=500)
    action_required: bool
    task_title: str | None = Field(default=None, max_length=150)
    task_description: str | None = Field(default=None, max_length=1000)
    priority: Priority
    deadline: date | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def consistent(self):
        if self.action_required and not (self.task_title and self.task_description):
            raise ValueError("Action requires a title and description")
        if not self.action_required and any((self.task_title, self.task_description, self.deadline)):
            raise ValueError("Non-actionable messages cannot specify a task or deadline")
        return self

class CompleteInput(BaseModel):
    email_id: str = Field(min_length=1, max_length=256)
    source: Literal["gmail", "synthetic"] = "synthetic"

class SheetCompleteInput(CompleteInput):
    sheet_key: str = Field(min_length=64, max_length=64)
