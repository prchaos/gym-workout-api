import json
import os
import re
from collections import Counter
from datetime import date
from typing import List

import requests
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from catalog import CARDIO_EXERCISES, CATEGORY_LOOKUP, infer_category
from db_models import WorkoutExercise, WorkoutRecord
from models import AchievementInfo, ExerciseEntry, WorkoutCreate, WorkoutResponse

MILESTONES = [10, 50, 100, 250, 500, 1000]
WORD_TO_NUMBER = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _word_or_int_to_int(token: str) -> int | None:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return WORD_TO_NUMBER.get(token)


def _strip_json_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    return cleaned


def parse_voice_to_workout(text: str, user_id: str = "default") -> tuple[WorkoutCreate, bool]:
    gemini_key = os.getenv("GEMINI_API_KEY")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    if gemini_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent"
        prompt = (
            "Convert workout voice text into JSON with keys: "
            "session_type (string), exercises (array). "
            "Each exercise item can include name, sets, reps, weight, duration_minutes, is_cardio. "
            "Infer category as push/pull/legs/cardio/unknown based on common fitness usage. "
            "Return strict JSON only."
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"text": f"Voice input: {text}"},
                    ]
                }
            ]
        }
        try:
            resp = requests.post(url, params={"key": gemini_key}, json=body, timeout=20)
            resp.raise_for_status()
            payload = resp.json()
            model_text = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(_strip_json_fence(model_text))

            exercises = [
                ExerciseEntry(
                    name=item["name"],
                    category=item.get("category") or infer_category(item["name"]),
                    sets=item.get("sets"),
                    reps=item.get("reps"),
                    weight=item.get("weight"),
                    duration_minutes=item.get("duration_minutes"),
                    is_cardio=bool(item.get("is_cardio", False)),
                )
                for item in parsed.get("exercises", [])
            ]
            workout = WorkoutCreate(
                user_id=user_id,
                workout_date=date.today(),
                session_type=parsed.get("session_type", "voice workout"),
                exercises=exercises,
                source="voice",
                raw_voice_text=text,
            )
            return workout, True
        except Exception:
            # Fall back to deterministic parser when Gemini is unavailable or returns invalid JSON.
            pass

    session_type = "voice workout"
    split_dot = [part.strip() for part in text.split(".", maxsplit=1)]
    details = text
    if len(split_dot) == 2 and split_dot[0]:
        session_type = split_dot[0]
        details = split_dot[1]

    exercises: List[ExerciseEntry] = []

    set_pattern = re.compile(
        r"(?P<sets>\\w+)\\s+sets?\\s+of\\s+(?P<weight>[\\d\\.]+\\s?(?:kg|lb|lbs|plates)?)\\s+(?P<name>[a-zA-Z\\-\\s]+)",
        re.IGNORECASE,
    )
    for match in set_pattern.finditer(details):
        set_count = _word_or_int_to_int(match.group("sets"))
        name = match.group("name").strip().lower()
        exercises.append(
            ExerciseEntry(
                name=name,
                sets=set_count,
                weight=match.group("weight"),
                category=infer_category(name),
                is_cardio=infer_category(name) == "cardio",
            )
        )

    cardio_pattern = re.compile(
        r"(?P<minutes>\\d+)\\s*minutes?\\s+(?P<name>[a-zA-Z\\-\\s]+)",
        re.IGNORECASE,
    )
    for match in cardio_pattern.finditer(details):
        name = match.group("name").strip().lower()
        exercises.append(
            ExerciseEntry(
                name=name,
                duration_minutes=int(match.group("minutes")),
                category="cardio",
                is_cardio=True,
            )
        )

    if not exercises:
        exercises.append(
            ExerciseEntry(
                name=details.strip().lower() or "unknown exercise",
                category=infer_category(details),
                is_cardio=infer_category(details) == "cardio",
            )
        )

    workout = WorkoutCreate(
        user_id=user_id,
        workout_date=date.today(),
        session_type=session_type,
        exercises=exercises,
        source="voice",
        raw_voice_text=text,
    )
    return workout, False


def to_response(record: WorkoutRecord) -> WorkoutResponse:
    return WorkoutResponse(
        id=record.id,
        user_id=record.user_id,
        workout_date=record.workout_date,
        session_type=record.session_type,
        source=record.source,
        raw_voice_text=record.raw_voice_text,
        created_at=record.created_at,
        exercises=[
            ExerciseEntry(
                name=e.name,
                category=e.category,
                sets=e.sets,
                reps=e.reps,
                weight=e.weight,
                duration_minutes=e.duration_minutes,
                is_cardio=e.is_cardio,
            )
            for e in record.exercises
        ],
    )


def create_workout(db: Session, workout: WorkoutCreate) -> WorkoutRecord:
    workout_date = workout.workout_date or date.today()
    record = WorkoutRecord(
        user_id=workout.user_id,
        workout_date=workout_date,
        session_type=workout.session_type,
        source=workout.source,
        raw_voice_text=workout.raw_voice_text,
    )

    for entry in workout.exercises:
        record.exercises.append(
            WorkoutExercise(
                name=entry.name,
                category=entry.category or infer_category(entry.name),
                sets=entry.sets,
                reps=entry.reps,
                weight=entry.weight,
                duration_minutes=entry.duration_minutes,
                is_cardio=entry.is_cardio,
            )
        )

    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_achievement_info(db: Session, user_id: str) -> AchievementInfo:
    total = db.scalar(select(func.count()).select_from(WorkoutRecord).where(WorkoutRecord.user_id == user_id)) or 0
    milestone = total if total in MILESTONES else None
    message = f"Milestone reached: {milestone} workouts completed." if milestone else None
    return AchievementInfo(total_workouts=total, milestone_reached=milestone, message=message)


def get_recommendations(db: Session, user_id: str) -> tuple[list[str], list[str], bool]:
    rows = db.execute(
        select(WorkoutExercise.name, WorkoutExercise.category)
        .join(WorkoutRecord, WorkoutRecord.id == WorkoutExercise.workout_id)
        .where(WorkoutRecord.user_id == user_id)
    ).all()

    performed = [name for name, _ in rows]
    if not rows:
        return [], CARDIO_EXERCISES[:2] + CATEGORY_LOOKUP["push"][:2], False

    categories = [category or infer_category(name) for name, category in rows]
    top_category = Counter(categories).most_common(1)[0][0]

    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        try:
            model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            prompt = (
                "Given a user's performed exercises and a category catalog, provide 5 concise exercise recommendations as JSON array only."
                f" Performed: {performed}. "
                f"Catalog: {CATEGORY_LOOKUP}."
            )
            resp = requests.post(
                url,
                params={"key": gemini_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=20,
            )
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            recs = json.loads(_strip_json_fence(text))
            if isinstance(recs, list):
                return performed, [str(x) for x in recs][:5], True
        except Exception:
            pass

    pool = CATEGORY_LOOKUP.get(top_category, CATEGORY_LOOKUP["push"])
    unique_performed = {x.lower() for x in performed}
    recs = [name for name in pool if name.lower() not in unique_performed][:5]
    if len(recs) < 5:
        for name in CARDIO_EXERCISES:
            if name.lower() not in unique_performed and name not in recs:
                recs.append(name)
            if len(recs) == 5:
                break
    return performed, recs, False
