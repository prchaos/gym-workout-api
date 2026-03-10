from pydantic import BaseModel
from typing import List, Optional
from datetime import date

class ExerciseSet(BaseModel):
    machine_name: str
    weight: str  # String to handle "30kg" or "2 plates"
    reps: int

class Workout(BaseModel):
    id: Optional[int] = None
    date: date
    session_type: str  # e.g., "Chest and Shoulders"
    sets: List[ExerciseSet]

class WorkoutUpdate(BaseModel):
    date: Optional[date] = None
    session_type: Optional[str] = None
    sets: Optional[List[ExerciseSet]] = None