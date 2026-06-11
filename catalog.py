PUSH_EXERCISES = [
    "Dumbbell Bench Press",
    "Barbell Bench Press",
    "Incline Dumbbell Press",
    "Shoulder Press",
    "Lateral Raise",
    "Tricep Pushdown",
    "Overhead Tricep Extension",
    "Dip",
]

PULL_EXERCISES = [
    "Pull-Up",
    "Lat Pulldown",
    "Barbell Row",
    "Seated Cable Row",
    "Face Pull",
    "Bicep Curl",
    "Hammer Curl",
    "Rear Delt Fly",
]

LEG_EXERCISES = [
    "Back Squat",
    "Front Squat",
    "Leg Press",
    "Romanian Deadlift",
    "Hamstring Curl",
    "Leg Extension",
    "Calf Raise",
    "Walking Lunge",
]

CARDIO_EXERCISES = [
    "Running",
    "Ski-Erg",
    "Cycling",
    "Swimming",
    "Rowing",
    "Crosstrainer",
    "Cross Trainer",
]

CATEGORY_LOOKUP = {
    "push": PUSH_EXERCISES,
    "pull": PULL_EXERCISES,
    "legs": LEG_EXERCISES,
    "cardio": CARDIO_EXERCISES,
}


def infer_category(exercise_name: str) -> str:
    lowered = exercise_name.strip().lower()
    for category, exercises in CATEGORY_LOOKUP.items():
        lowered_exercises = [item.lower() for item in exercises]
        if lowered in lowered_exercises:
            return category

    for category, exercises in CATEGORY_LOOKUP.items():
        lowered_exercises = [item.lower() for item in exercises]
        if any(item in lowered for item in lowered_exercises):
            return category

    if any(term in lowered for term in ["run", "row", "cycle", "swim", "ski", "cross"]):
        return "cardio"

    return "unknown"
