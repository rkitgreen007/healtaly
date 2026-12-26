from uuid import uuid4
from app.schemas import DailyTargets, MacroTotals, MealEntry, UserDayState


class DiaryStore:
    def __init__(self) -> None:
        self._days: dict[tuple[str, str], UserDayState] = {}

    def get_or_create(self, user_id: str, date: str) -> UserDayState:
        key = (user_id, date)
        if key not in self._days:
            self._days[key] = UserDayState(user_id=user_id, date=date)
        return self._days[key]

    def add_meal(
        self,
        user_id: str,
        date: str,
        meal: str,
        item: str,
        calories: int,
        protein_g: float,
        carbs_g: float,
        fat_g: float,
    ) -> MealEntry:
        day = self.get_or_create(user_id, date)
        entry = MealEntry(
            id=uuid4().hex[:8],
            meal=meal,  # type: ignore[arg-type]
            item=item,
            calories=calories,
            protein_g=protein_g,
            carbs_g=carbs_g,
            fat_g=fat_g,
        )
        day.meals.append(entry)
        return entry

    def log_activity(self, user_id: str, date: str, steps: int, exercise_kcal: int) -> UserDayState:
        day = self.get_or_create(user_id, date)
        day.active_steps += max(0, steps)
        day.exercise_kcal += max(0, exercise_kcal)
        return day

    def update_targets(
        self,
        user_id: str,
        date: str,
        calories: int,
        protein_g: float,
        carbs_g: float,
        fat_g: float,
    ) -> DailyTargets:
        day = self.get_or_create(user_id, date)
        day.targets = DailyTargets(
            calories=calories,
            protein_g=protein_g,
            carbs_g=carbs_g,
            fat_g=fat_g,
        )
        return day.targets

    def summary(self, user_id: str, date: str) -> dict:
        day = self.get_or_create(user_id, date)
        consumed = MacroTotals(
            calories=sum(m.calories for m in day.meals),
            protein_g=round(sum(m.protein_g for m in day.meals), 1),
            carbs_g=round(sum(m.carbs_g for m in day.meals), 1),
            fat_g=round(sum(m.fat_g for m in day.meals), 1),
        )
        adjusted_budget = day.targets.calories + int(round(day.exercise_kcal * 0.5))
        return {
            "date": day.date,
            "targets": day.targets.model_dump(),
            "consumed": consumed.model_dump(),
            "remaining": {
                "calories": adjusted_budget - consumed.calories,
                "protein_g": round(day.targets.protein_g - consumed.protein_g, 1),
                "carbs_g": round(day.targets.carbs_g - consumed.carbs_g, 1),
                "fat_g": round(day.targets.fat_g - consumed.fat_g, 1),
            },
            "active_steps": day.active_steps,
            "exercise_kcal": day.exercise_kcal,
            "adjusted_calorie_budget": adjusted_budget,
            "meals_count": len(day.meals),
        }


diary_store = DiaryStore()
