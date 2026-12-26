from typing import Annotated, Literal
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from pydantic import BaseModel, Field

from app.store import diary_store


FOOD_DB: dict[str, tuple[int, float, float, float]] = {
    "cappuccino": (120, 6.0, 9.0, 5.5),
    "cornetto": (260, 5.0, 31.0, 13.0),
    "risotto alla milanese": (540, 14.0, 74.0, 19.0),
    "cotoletta alla milanese": (620, 38.0, 26.0, 39.0),
    "insalata mista": (95, 3.0, 8.0, 5.5),
    "salmone grigliato": (360, 39.0, 0.0, 21.0),
    "yogurt greco": (130, 17.0, 6.0, 4.0),
}


class LookupFoodInput(BaseModel):
    query: str = Field(..., description="Nome dell'alimento o piatto da cercare.")


class LogMealInput(BaseModel):
    meal: Literal["colazione", "pranzo", "cena", "spuntino"]
    item: str = Field(..., description="Descrizione del pasto.")
    calories: int = Field(..., ge=0, le=4000)
    protein_g: float = Field(..., ge=0, le=300)
    carbs_g: float = Field(..., ge=0, le=500)
    fat_g: float = Field(..., ge=0, le=250)


class LogActivityInput(BaseModel):
    steps: int = Field(default=0, ge=0, le=100000)
    exercise_kcal: int = Field(default=0, ge=0, le=5000)


class SetTargetsInput(BaseModel):
    calories: int = Field(..., ge=1000, le=6000)
    protein_g: float = Field(..., ge=20, le=400)
    carbs_g: float = Field(..., ge=20, le=700)
    fat_g: float = Field(..., ge=15, le=250)


def build_tools(user_id: str, date: str):
    @tool(args_schema=LookupFoodInput)
    def lookup_food(query: str) -> dict:
        """Cerca valori nutrizionali indicativi nel database alimentare locale."""
        key = query.lower().strip()
        for name, vals in FOOD_DB.items():
            if key in name or name in key:
                cal, pro, cho, fat = vals
                return {"match": name, "calories": cal, "protein_g": pro, "carbs_g": cho, "fat_g": fat}
        return {"match": None, "note": "Alimento non nel database locale; stima con cautela e dichiara che è una stima."}

    @tool(args_schema=LogMealInput)
    def log_meal(
        meal: str,
        item: str,
        calories: int,
        protein_g: float,
        carbs_g: float,
        fat_g: float,
        state: Annotated[dict, InjectedState] | None = None,
    ) -> dict:
        """Registra un pasto nel diario giornaliero dell'utente."""
        _ = state
        entry = diary_store.add_meal(user_id, date, meal, item, calories, protein_g, carbs_g, fat_g)
        return {"logged": entry.model_dump(), "summary": diary_store.summary(user_id, date)}

    @tool(args_schema=LogActivityInput)
    def log_activity(steps: int = 0, exercise_kcal: int = 0) -> dict:
        """Aggiorna passi ed energia consumata dall'allenamento nella giornata."""
        day = diary_store.log_activity(user_id, date, steps, exercise_kcal)
        return {
            "active_steps": day.active_steps,
            "exercise_kcal": day.exercise_kcal,
            "summary": diary_store.summary(user_id, date),
        }

    @tool
    def get_daily_summary() -> dict:
        """Restituisce target, consumato, residuo macro e budget calorico aggiustato."""
        return diary_store.summary(user_id, date)

    @tool(args_schema=SetTargetsInput)
    def set_daily_targets(calories: int, protein_g: float, carbs_g: float, fat_g: float) -> dict:
        """Aggiorna i target giornalieri di calorie e macronutrienti."""
        targets = diary_store.update_targets(user_id, date, calories, protein_g, carbs_g, fat_g)
        return {"targets": targets.model_dump(), "summary": diary_store.summary(user_id, date)}

    return [lookup_food, log_meal, log_activity, get_daily_summary, set_daily_targets]
