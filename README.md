# IronLog Workout API

Expanded implementation of workout tracking with:

- Persistent storage with SQLAlchemy (SQLite locally, Cloud SQL PostgreSQL in cloud).
- Next.js web UI with selector-driven workout creation.
- Mobile-friendly responsive Next.js frontend (Android/iOS browser compatible).
- Voice workout capture with browser speech recognition + backend parser.
- Gemini-assisted voice-to-JSON parsing and recommendation support.
- Automatic date stamping for voice workouts.
- Achievements and milestones at 10, 50, 100, 250, 500, 1000 workouts.
- Push/Pull/Legs and cardio exercise catalogs.
- Docker packaging and Cloud Run deployment with autoscaling.

## API Highlights

- `POST /workouts/` create workout
- `GET /workouts/?user_id=default` list workouts
- `PUT /workouts/{id}` edit workout
- `DELETE /workouts/{id}` delete workout
- `POST /voice/parse` parse voice text to workout JSON
- `POST /voice/workouts` parse + save voice workout (auto date)
- `GET /achievements/{user_id}` milestone status
- `GET /catalog/push-pull-legs` grouped resistance exercise index
- `GET /catalog/cardio` cardio exercise index
- `GET /recommendations/{user_id}` recommended exercises

## Local Run (No Cloud Required)

1. Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Optional environment setup:

```bash
cp .env.example .env
# edit .env and add GEMINI_API_KEY if you want Gemini features
```

3. Start app:

```bash
uvicorn main:app --reload --port 8080
```

4. Start Next.js frontend:

```bash
cd frontend-next
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8080 npm run dev
```

5. Open:

- API docs: http://localhost:8080/docs
- Next.js UI: http://localhost:3000

The Next.js UI now includes:

- Selector-driven workout builder with auto date
- Voice workout capture (browser speech recognition + backend parse/save)
- Achievements/milestones panel
- Recommendations panel

## Local Docker Test

```bash
docker build -t ironlog-api:local .
docker run --rm -p 8080:8080 --env-file .env ironlog-api:local
```

## Cloud SQL + Cloud Run Deployment

1. Create Cloud SQL PostgreSQL instance and database/user.
2. Create Artifact Registry Docker repo.
3. Create Secret Manager secret named `GEMINI_API_KEY` (optional but recommended).
4. Export deployment env vars and run script:

```bash
chmod +x deploy/cloud_run_deploy.sh
export PROJECT_ID="your-project"
export REGION="us-central1"
export SERVICE_NAME="ironlog-api"
export REPO_NAME="ironlog-repo"
export IMAGE_NAME="ironlog-api"
export CLOUDSQL_INSTANCE="your-project:us-central1:your-sql-instance"
export DB_USER="appuser"
export DB_PASS="strong-password"
export DB_NAME="workouts"
./deploy/cloud_run_deploy.sh
```

Cloud Run is configured with `--min-instances=0` and `--max-instances=10` for autoscaling.

## Notes

- If `GEMINI_API_KEY` is not set, the app uses a deterministic fallback parser/recommender.
- For fully native mobile apps, you can wrap this API using Flutter/React Native later; current UI is mobile-browser compatible.
