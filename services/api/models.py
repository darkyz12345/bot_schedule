from pydantic import BaseModel
from typing import List

class Group(BaseModel):
    id: int
    name: str

class ScheduleItem(BaseModel):
    id: int
    subject: dict
    tutors: list
    roomId: str | None
    startTimme: str
    endTime: str