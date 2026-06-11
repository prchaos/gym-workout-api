from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ExerciseEntry(BaseModel):
    name: str
    category: Optional[str] = None
    sets: Optional[int] = None
    reps: Optional[int] = None
    weight: Optional[str] = None
    duration_minutes: Optional[int] = None
    is_cardio: bool = False


class WorkoutCreate(BaseModel):
    user_id: str = "default"
    workout_date: Optional[date] = None
    session_type: str
    exercises: List[ExerciseEntry] = Field(default_factory=list)
    source: str = "manual"
    raw_voice_text: Optional[str] = None


class WorkoutUpdate(BaseModel):
    workout_date: Optional[date] = None
    session_type: Optional[str] = None
    exercises: Optional[List[ExerciseEntry]] = None
    source: Optional[str] = None
    raw_voice_text: Optional[str] = None


class WorkoutResponse(BaseModel):
    id: int
    user_id: str
    workout_date: date
    session_type: str
    exercises: List[ExerciseEntry]
    source: str
    raw_voice_text: Optional[str] = None
    created_at: datetime


class AchievementInfo(BaseModel):
    total_workouts: int
    milestone_reached: Optional[int] = None
    message: Optional[str] = None


class WorkoutCreateResponse(BaseModel):
    workout: WorkoutResponse
    achievement: AchievementInfo


class VoiceParseRequest(BaseModel):
    user_id: str = "default"
    text: str


class VoiceParseResponse(BaseModel):
    parsed_workout: WorkoutCreate
    used_gemini: bool


class RecommendationResponse(BaseModel):
    user_id: str
    based_on: List[str]
    recommendations: List[str]
    used_gemini: bool