from fastapi import FastAPI, HTTPException
from models import Workout, WorkoutUpdate
from typing import List

app = FastAPI(title="IronLog Workout API")

# Temporary in-memory database
db: List[Workout] = []

@app.get("/")
def read_root():
    return {"message": "Welcome to IronLog API. Go to /docs for Swagger UI."}

# CREATE
@app.post("/workouts/", response_model=Workout)
def create_workout(workout: Workout):
    workout.id = len(db) + 1
    db.append(workout)
    return workout

# READ ALL
@app.get("/workouts/", response_model=List[Workout])
def get_workouts():
    return db

# READ ONE
@app.get("/workouts/{workout_id}", response_model=Workout)
def get_workout(workout_id: int):
    for w in db:
        if w.id == workout_id:
            return w
    raise HTTPException(status_code=404, detail="Workout not found")

# UPDATE
@app.put("/workouts/{workout_id}", response_model=Workout)
def update_workout(workout_id: int, update_data: WorkoutUpdate):
    for i, w in enumerate(db):
        if w.id == workout_id:
            stored_data = w.model_dump()
            update_dict = update_data.model_dump(exclude_unset=True)
            updated_workout = Workout(**{**stored_data, **update_dict})
            db[i] = updated_workout
            return updated_workout
    raise HTTPException(status_code=404, detail="Workout not found")

# DELETE ALL
@app.delete("/workouts/")
def delete_all_workouts():
    deleted_count = len(db)
    db.clear()
    return {"message": "All workouts deleted", "deleted_count": deleted_count}

# DELETE
@app.delete("/workouts/{workout_id}")
def delete_workout(workout_id: int):
    for i, w in enumerate(db):
        if w.id == workout_id:
            db.pop(i)
            return {"message": "Workout deleted"}
    raise HTTPException(status_code=404, detail="Workout not found")