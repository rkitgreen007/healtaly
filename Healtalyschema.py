from typing import Literal
from pydantic import BaseModel, Field


class MacroTotals(BaseModel):
    calories: int = 0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0


class MealEntry(BaseModel):
    id: str
    meal: Literal["colazione", "pranzo", "cena", "spuntino"]
    item: str
    calories: int
    protein_g: float
    carbs_g: float
    fat_g: float


class DailyTargets(BaseModel):
    calories: int = 2100
    protein_g: float = 145.0
    carbs_g: float = 220.0
    fat_g: float = 68.0


class UserDayState(BaseModel):
    user_id: str
    date: str
    targets: DailyTargets = Field(default_factory=DailyTargets)
    meals: list[MealEntry] = Field(default_factory=list)
    active_steps: int = 0
    exercise_kcal: int = 0


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    user_id: str = Field(default="utente-milano", min_length=1, max_length=128)
    date: str = Field(default="2026-12-26", pattern=r"^\d{4}-\d{2}-\d{2}$")
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    thread_id: str
    reply: str
    tools_used: list[str]
    summary: dict
