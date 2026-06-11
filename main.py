from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from catalog import CATEGORY_LOOKUP, CARDIO_EXERCISES
from db import Base, engine, get_db
from db_models import WorkoutExercise, WorkoutRecord
from models import (
    RecommendationResponse,
    VoiceParseRequest,
    VoiceParseResponse,
    WorkoutCreate,
    WorkoutCreateResponse,
    WorkoutResponse,
    WorkoutUpdate,
)
from services import create_workout, get_achievement_info, get_recommendations, parse_voice_to_workout, to_response

app = FastAPI(title="IronLog Workout API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_origin_regex=r"https?://(localhost|127\\.0\\.0\\.1)(:\\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/")
def read_root() -> dict:
    return {
        "message": "Welcome to IronLog API.",
        "swagger": "/docs",
        "frontend": "http://localhost:3000",
    }


@app.post("/workouts/", response_model=WorkoutCreateResponse)
def create_workout_endpoint(workout: WorkoutCreate, db: Session = Depends(get_db)) -> WorkoutCreateResponse:
    record = create_workout(db, workout)
    achievement = get_achievement_info(db, workout.user_id)
    return WorkoutCreateResponse(workout=to_response(record), achievement=achievement)


@app.get("/workouts/", response_model=list[WorkoutResponse])
def get_workouts(user_id: str = Query("default"), db: Session = Depends(get_db)) -> list[WorkoutResponse]:
    records = db.scalars(
        select(WorkoutRecord)
        .where(WorkoutRecord.user_id == user_id)
        .options(selectinload(WorkoutRecord.exercises))
        .order_by(WorkoutRecord.created_at.desc())
    ).all()
    return [to_response(r) for r in records]


@app.get("/workouts/{workout_id}", response_model=WorkoutResponse)
def get_workout(workout_id: int, db: Session = Depends(get_db)) -> WorkoutResponse:
    record = db.scalar(
        select(WorkoutRecord)
        .where(WorkoutRecord.id == workout_id)
        .options(selectinload(WorkoutRecord.exercises))
    )
    if not record:
        raise HTTPException(status_code=404, detail="Workout not found")
    return to_response(record)


@app.put("/workouts/{workout_id}", response_model=WorkoutResponse)
def update_workout(workout_id: int, update_data: WorkoutUpdate, db: Session = Depends(get_db)) -> WorkoutResponse:
    record = db.scalar(
        select(WorkoutRecord)
        .where(WorkoutRecord.id == workout_id)
        .options(selectinload(WorkoutRecord.exercises))
    )
    if not record:
        raise HTTPException(status_code=404, detail="Workout not found")

    if update_data.workout_date is not None:
        record.workout_date = update_data.workout_date
    if update_data.session_type is not None:
        record.session_type = update_data.session_type
    if update_data.source is not None:
        record.source = update_data.source
    if update_data.raw_voice_text is not None:
        record.raw_voice_text = update_data.raw_voice_text
    if update_data.exercises is not None:
        record.exercises.clear()
        for e in update_data.exercises:
            record.exercises.append(
                WorkoutExercise(
                    name=e.name,
                    category=e.category,
                    sets=e.sets,
                    reps=e.reps,
                    weight=e.weight,
                    duration_minutes=e.duration_minutes,
                    is_cardio=e.is_cardio,
                )
            )

    db.add(record)
    db.commit()
    db.refresh(record)
    return to_response(record)


@app.delete("/workouts/")
def delete_all_workouts(user_id: str = Query("default"), db: Session = Depends(get_db)) -> dict:
    deleted = db.execute(delete(WorkoutRecord).where(WorkoutRecord.user_id == user_id))
    db.commit()
    return {"message": "Workouts deleted", "deleted_count": deleted.rowcount or 0}


@app.delete("/workouts/{workout_id}")
def delete_workout(workout_id: int, db: Session = Depends(get_db)) -> dict:
    record = db.scalar(select(WorkoutRecord).where(WorkoutRecord.id == workout_id))
    if not record:
        raise HTTPException(status_code=404, detail="Workout not found")

    db.delete(record)
    db.commit()
    return {"message": "Workout deleted", "id": workout_id}


@app.post("/voice/parse", response_model=VoiceParseResponse)
def parse_voice(request: VoiceParseRequest) -> VoiceParseResponse:
    parsed, used_gemini = parse_voice_to_workout(request.text, user_id=request.user_id)
    return VoiceParseResponse(parsed_workout=parsed, used_gemini=used_gemini)


@app.post("/voice/workouts", response_model=WorkoutCreateResponse)
def create_voice_workout(request: VoiceParseRequest, db: Session = Depends(get_db)) -> WorkoutCreateResponse:
    parsed, _ = parse_voice_to_workout(request.text, user_id=request.user_id)
    if parsed.workout_date is None:
        parsed.workout_date = date.today()
    record = create_workout(db, parsed)
    achievement = get_achievement_info(db, parsed.user_id)
    return WorkoutCreateResponse(workout=to_response(record), achievement=achievement)


@app.get("/achievements/{user_id}")
def get_achievements(user_id: str, db: Session = Depends(get_db)):
    return get_achievement_info(db, user_id)


@app.get("/catalog/push-pull-legs")
def push_pull_legs_index() -> dict:
    return {
        "push": CATEGORY_LOOKUP["push"],
        "pull": CATEGORY_LOOKUP["pull"],
        "legs": CATEGORY_LOOKUP["legs"],
    }


@app.get("/catalog/cardio")
def cardio_index() -> dict:
    return {"cardio": CARDIO_EXERCISES}


@app.get("/recommendations/{user_id}", response_model=RecommendationResponse)
def recommendations(user_id: str, db: Session = Depends(get_db)) -> RecommendationResponse:
    based_on, recs, used_gemini = get_recommendations(db, user_id)
    return RecommendationResponse(
        user_id=user_id,
        based_on=based_on,
        recommendations=recs,
        used_gemini=used_gemini,
    )