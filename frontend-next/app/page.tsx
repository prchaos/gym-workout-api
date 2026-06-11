"use client";

import { useEffect, useMemo, useState } from "react";

type SessionType = "Push" | "Pull" | "Legs" | "Cardio";
type MenuSection = "voice" | "manual" | "stored" | "achievements" | "recommendations";

type WorkoutItem = {
  id: number;
  user_id: string;
  workout_date: string;
  session_type: string;
  source: string;
  raw_voice_text?: string | null;
  created_at: string;
  exercises: Array<{
    name: string;
    sets?: number | null;
    reps?: number | null;
    weight?: string | null;
    duration_minutes?: number | null;
  }>;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080";
const DEFAULT_USER_ID = "Grant Ashenden";

const NAMES = [
  "dumbbell bench press",
  "lateral raise",
  "tricep pushdown",
  "cable fly",
] as const;

const SETS = [1, 2, 3, 4, 5] as const;
const REP_OPTIONS = [3, 4, 5, 6, 7, 8, 9, 10] as const;
const WEIGHTS = [
  "2kg",
  "4kg",
  "5kg",
  "6kg",
  "7kg",
  "8kg",
  "9kg",
  "10kg",
  "12kg",
  "14kg",
  "15kg",
  "16kg",
  "18kg",
  "20kg",
  "22.5kg",
  "25kg",
  "27.5kg",
  "30kg",
] as const;

function isoToday(): string {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function displayDate(iso: string): string {
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}

export default function Page() {
  const [activeSection, setActiveSection] = useState<MenuSection>("manual");
  const [userId, setUserId] = useState<string>(() => {
    if (typeof window === "undefined") {
      return DEFAULT_USER_ID;
    }
    const saved = window.localStorage.getItem("ironlog_user_id");
    return saved || DEFAULT_USER_ID;
  });
  const [workoutDateIso] = useState(isoToday());
  const [sessionType, setSessionType] = useState<SessionType>("Push");
  const [name, setName] = useState<(typeof NAMES)[number]>("dumbbell bench press");
  const [sets, setSets] = useState<number>(3);
  const [repsBySet, setRepsBySet] = useState<number[]>([10, 10, 10]);
  const [weight, setWeight] = useState<(typeof WEIGHTS)[number]>("20kg");
  const [voiceText, setVoiceText] = useState("");
  const [achievementMessage, setAchievementMessage] = useState("No milestones yet.");
  const [recommendations, setRecommendations] = useState<string[]>([]);
  const [usedGeminiForRecs, setUsedGeminiForRecs] = useState(false);
  const [storedWorkouts, setStoredWorkouts] = useState<WorkoutItem[]>([]);
  const [storedStatus, setStoredStatus] = useState("");
  const [voiceDateFilter, setVoiceDateFilter] = useState(isoToday());
  const [status, setStatus] = useState("");
  const [voiceStatus, setVoiceStatus] = useState("");

  const [recognition, setRecognition] = useState<any>(null);

  const generatedJsonObject = useMemo(() => {
    return [
      {
        name,
        sets,
        reps: repsBySet,
        weight,
      },
    ];
  }, [name, sets, repsBySet, weight]);

  const generatedJsonText = useMemo(() => {
    return JSON.stringify(generatedJsonObject, null, 2);
  }, [generatedJsonObject]);

  function updateSetCount(nextCount: number) {
    setSets(nextCount);
    setRepsBySet((prev) => {
      const next = Array.from({ length: nextCount }, (_, i) => prev[i] ?? 10);
      return next;
    });
  }

  function updateRepAt(index: number, value: number) {
    setRepsBySet((prev) => {
      const copy = [...prev];
      copy[index] = value;
      return copy;
    });
  }

  async function loadAchievement() {
    try {
      const encodedUser = encodeURIComponent(userId || DEFAULT_USER_ID);
      const res = await fetch(`${API_BASE}/achievements/${encodedUser}`);
      if (!res.ok) throw new Error("Failed to load achievements");
      const data = await res.json();
      setAchievementMessage(data.message || `Total workouts: ${data.total_workouts}`);
    } catch (err) {
      setAchievementMessage(`Failed to load achievements: ${(err as Error).message}`);
    }
  }

  async function loadRecommendations() {
    try {
      const encodedUser = encodeURIComponent(userId || DEFAULT_USER_ID);
      const res = await fetch(`${API_BASE}/recommendations/${encodedUser}`);
      if (!res.ok) throw new Error("Failed to load recommendations");
      const data = await res.json();
      setRecommendations(Array.isArray(data.recommendations) ? data.recommendations : []);
      setUsedGeminiForRecs(Boolean(data.used_gemini));
    } catch (err) {
      setStatus(`Failed to load recommendations: ${(err as Error).message}`);
    }
  }

  async function loadAllWorkouts() {
    try {
      const encodedUser = encodeURIComponent(userId || DEFAULT_USER_ID);
      const res = await fetch(`${API_BASE}/workouts/?user_id=${encodedUser}`);
      if (!res.ok) throw new Error("Failed to load workouts");
      const data = await res.json();
      const workouts = Array.isArray(data) ? (data as WorkoutItem[]) : [];
      setStoredWorkouts(workouts);
      setStoredStatus(workouts.length ? `Loaded ${workouts.length} workouts.` : "No workouts stored yet.");
    } catch (err) {
      setStoredStatus(`Failed to load workouts: ${(err as Error).message}`);
      setStoredWorkouts([]);
    }
  }

  async function loadAllVoiceWorkouts() {
    try {
      const encodedUser = encodeURIComponent(userId || DEFAULT_USER_ID);
      const res = await fetch(`${API_BASE}/workouts/?user_id=${encodedUser}`);
      if (!res.ok) throw new Error("Failed to load workouts");
      const data = await res.json();
      const workouts = (Array.isArray(data) ? data : []) as WorkoutItem[];
      const voiceOnly = workouts.filter((item) => item.source === "voice");
      setStoredWorkouts(voiceOnly);
      setStoredStatus(voiceOnly.length ? `Loaded ${voiceOnly.length} voice workouts.` : "No voice workouts found.");
    } catch (err) {
      setStoredStatus(`Failed to load voice workouts: ${(err as Error).message}`);
      setStoredWorkouts([]);
    }
  }

  async function findVoiceWorkoutsByDate() {
    try {
      const encodedUser = encodeURIComponent(userId || DEFAULT_USER_ID);
      const res = await fetch(`${API_BASE}/workouts/?user_id=${encodedUser}`);
      if (!res.ok) throw new Error("Failed to load workouts");
      const data = await res.json();
      const workouts = (Array.isArray(data) ? data : []) as WorkoutItem[];
      const voiceOnDate = workouts.filter((item) => item.source === "voice" && item.workout_date === voiceDateFilter);
      setStoredWorkouts(voiceOnDate);
      if (!voiceOnDate.length) {
        setStoredStatus("No workouts recorded on this day");
        return;
      }
      setStoredStatus(`Loaded ${voiceOnDate.length} voice workout(s) on ${displayDate(voiceDateFilter)}.`);
    } catch (err) {
      setStoredStatus(`Failed to filter workouts: ${(err as Error).message}`);
      setStoredWorkouts([]);
    }
  }

  async function deleteWorkoutById(workoutId: number) {
    try {
      const res = await fetch(`${API_BASE}/workouts/${workoutId}`, {
        method: "DELETE",
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || "Failed to delete workout");
      }
      setStoredStatus(`Workout ${workoutId} deleted.`);
      await loadAllWorkouts();
    } catch (err) {
      setStoredStatus(`Delete failed: ${(err as Error).message}`);
    }
  }

  async function editWorkoutCard(workout: WorkoutItem) {
    const nextSessionType = window.prompt("Update session type", workout.session_type);
    if (!nextSessionType || !nextSessionType.trim()) {
      return;
    }

    const payload = {
      session_type: nextSessionType.trim(),
    };

    try {
      const res = await fetch(`${API_BASE}/workouts/${workout.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || "Failed to edit workout");
      }
      setStoredStatus(`Workout ${workout.id} updated.`);
      await loadAllWorkouts();
    } catch (err) {
      setStoredStatus(`Edit failed: ${(err as Error).message}`);
    }
  }

  async function saveWorkout() {
    const apiExercises = repsBySet.map((rep) => ({
      name,
      sets: 1,
      reps: rep,
      weight,
    }));

    const payload = {
      user_id: userId,
      workout_date: workoutDateIso,
      session_type: sessionType,
      source: "manual",
      exercises: apiExercises,
    };

    try {
      const res = await fetch(`${API_BASE}/workouts/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || "Failed to save workout");
      }
      const result = await res.json();
      const message = result?.achievement?.message || "Workout saved";
      setStatus(message);
      await loadAchievement();
      await loadAllWorkouts();
    } catch (err) {
      setStatus(`Save failed: ${(err as Error).message}`);
    }
  }

  async function saveVoiceWorkout() {
    if (!voiceText.trim()) {
      setVoiceStatus("Please add voice text first.");
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/voice/workouts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: userId,
          text: voiceText,
        }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || "Failed to save voice workout");
      }
      const data = await res.json();
      setVoiceStatus(data?.achievement?.message || "Voice workout saved.");
      await loadAchievement();
      await loadRecommendations();
      await loadAllVoiceWorkouts();
    } catch (err) {
      setVoiceStatus(`Voice save failed: ${(err as Error).message}`);
    }
  }

  function startVoiceInput() {
    if (!recognition) {
      setVoiceStatus("Speech recognition not supported in this browser.");
      return;
    }
    recognition.start();
    setVoiceStatus("Listening...");
  }

  function stopVoiceInput() {
    recognition?.stop();
    setVoiceStatus("Voice capture stopped.");
  }

  useEffect(() => {
    const SpeechRecognitionCtor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognitionCtor) {
      return;
    }

    const instance = new SpeechRecognitionCtor();
    instance.lang = "en-US";
    instance.interimResults = true;
    instance.continuous = true;
    instance.onresult = (event: any) => {
      const transcript = Array.from(event.results)
        .map((result: any) => result[0]?.transcript || "")
        .join(" ");
      setVoiceText(transcript);
    };
    setRecognition(instance);

    return () => {
      instance.stop();
    };
  }, []);

  useEffect(() => {
    loadAchievement();
    loadRecommendations();
    loadAllWorkouts();
  }, [userId]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    window.localStorage.setItem("ironlog_user_id", userId || DEFAULT_USER_ID);
  }, [userId]);

  useEffect(() => {
    if (activeSection === "voice") {
      setVoiceText("");
      setVoiceStatus("");
    }
  }, [activeSection]);

  function renderWorkoutCard(workout: WorkoutItem) {
    const exerciseSummary = workout.exercises
      .map((item) => {
        const reps = item.reps ? `${item.reps} reps` : "";
        const weightValue = item.weight || "";
        const duration = item.duration_minutes ? `${item.duration_minutes}min` : "";
        return [item.name, reps, weightValue, duration].filter(Boolean).join(" ");
      })
      .join(" | ");

    return (
      <article className="workoutCard" key={workout.id}>
        <h3>
          #{workout.id} {workout.session_type}
        </h3>
        <p>
          <strong>Date:</strong> {displayDate(workout.workout_date)} <strong>Source:</strong> {workout.source}
        </p>
        {workout.raw_voice_text ? (
          <p>
            <strong>Voice Input:</strong> {workout.raw_voice_text}
          </p>
        ) : null}
        <p>
          <strong>Exercises:</strong> {exerciseSummary || "N/A"}
        </p>
        <div className="workoutActions">
          <button type="button" onClick={() => editWorkoutCard(workout)}>
            Edit
          </button>
          <button type="button" onClick={() => deleteWorkoutById(workout.id)}>
            Delete
          </button>
        </div>
      </article>
    );
  }

  return (
    <main>
      <header className="hero">
        <h1>IronLog</h1>
        <p className="subtitle">Select a function from the menu to manage your training.</p>
      </header>

      <section className="menuPanel">
        <div className="menuGrid">
          <button
            className={activeSection === "voice" ? "menuButton activeMenu" : "menuButton"}
            type="button"
            onClick={() => setActiveSection("voice")}
          >
            Voice Record Workout
          </button>
          <button
            className={activeSection === "manual" ? "menuButton activeMenu" : "menuButton"}
            type="button"
            onClick={() => setActiveSection("manual")}
          >
            Manual Record Workout
          </button>
          <button
            className={activeSection === "stored" ? "menuButton activeMenu" : "menuButton"}
            type="button"
            onClick={() => setActiveSection("stored")}
          >
            My Stored Workouts
          </button>
          <button
            className={activeSection === "achievements" ? "menuButton activeMenu" : "menuButton"}
            type="button"
            onClick={() => setActiveSection("achievements")}
          >
            Achievements
          </button>
          <button
            className={activeSection === "recommendations" ? "menuButton activeMenu" : "menuButton"}
            type="button"
            onClick={() => setActiveSection("recommendations")}
          >
            Recommendations
          </button>
        </div>
      </section>

      <section className="panel userPanel">
        <label>
          User ID
          <input value={userId} onChange={(e) => setUserId(e.target.value)} />
        </label>
      </section>

      {activeSection === "manual" ? (
        <section className="panel">
          <h2>Manual Record Workout</h2>
        <div className="grid">
          <label>
            Date (auto current)
            <input value={displayDate(workoutDateIso)} readOnly />
          </label>

          <label>
            Session Type
            <select value={sessionType} onChange={(e) => setSessionType(e.target.value as SessionType)}>
              <option value="Push">Push</option>
              <option value="Pull">Pull</option>
              <option value="Legs">Legs</option>
              <option value="Cardio">Cardio</option>
            </select>
          </label>

          <label>
            Name
            <select value={name} onChange={(e) => setName(e.target.value as (typeof NAMES)[number])}>
              {NAMES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label>
            Sets
            <select value={sets} onChange={(e) => updateSetCount(Number(e.target.value))}>
              {SETS.map((count) => (
                <option key={count} value={count}>
                  {count}
                </option>
              ))}
            </select>
          </label>

          <label>
            Weight
            <select value={weight} onChange={(e) => setWeight(e.target.value as (typeof WEIGHTS)[number])}>
              {WEIGHTS.map((w) => (
                <option key={w} value={w}>
                  {w}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="panel">
          <strong>Reps per set</strong>
          <div className="grid" style={{ marginTop: 8 }}>
            {Array.from({ length: sets }).map((_, idx) => (
              <label key={`rep-${idx}`}>
                Set {idx + 1} reps
                <select
                  value={repsBySet[idx] ?? 10}
                  onChange={(e) => updateRepAt(idx, Number(e.target.value))}
                >
                  {REP_OPTIONS.map((rep) => (
                    <option key={rep} value={rep}>
                      {rep}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
        </div>

        <label>
          Exercises (JSON array built from selectors)
          <textarea value={generatedJsonText} readOnly rows={8} />
        </label>

        <button type="button" onClick={saveWorkout}>
          Save Workout
        </button>
        <p className="note">{status}</p>
      </section>
      ) : null}

      {activeSection === "voice" ? (
        <section className="panel">
        <h2>Voice Record Workout</h2>
        <div className="grid" style={{ marginTop: 8 }}>
          <button type="button" onClick={startVoiceInput}>
            Start Voice Input
          </button>
          <button type="button" onClick={stopVoiceInput}>
            Stop
          </button>
        </div>
        <label style={{ marginTop: 8 }}>
          Voice text
          <textarea
            value={voiceText}
            onChange={(e) => setVoiceText(e.target.value)}
            placeholder="Push day. Two sets of 25kg dumbbell bench press..."
            rows={4}
          />
        </label>
        <button type="button" onClick={saveVoiceWorkout}>
          Parse + Save Voice Workout
        </button>
        <p className="note">{voiceStatus}</p>
      </section>
      ) : null}

      {activeSection === "stored" ? (
        <section className="panel">
          <h2>My Stored Workouts</h2>
          <div className="grid" style={{ marginTop: 8 }}>
            <button type="button" onClick={loadAllWorkouts}>
              Load All Stored Workouts
            </button>
            <button type="button" onClick={loadAllVoiceWorkouts}>
              Get All Voice Recorded Workouts
            </button>
          </div>
          <div className="grid" style={{ marginTop: 8 }}>
            <label>
              Find voice workouts by date
              <input type="date" value={voiceDateFilter} onChange={(e) => setVoiceDateFilter(e.target.value)} />
            </label>
            <button type="button" onClick={findVoiceWorkoutsByDate}>
              Find Voice Workouts
            </button>
          </div>
          <p className="note">{storedStatus}</p>
          <div className="workoutList">{storedWorkouts.map(renderWorkoutCard)}</div>
        </section>
      ) : null}

      {activeSection === "achievements" ? (
        <section className="panel">
        <h2>Achievements</h2>
        <p className="note">{achievementMessage}</p>
      </section>
      ) : null}

      {activeSection === "recommendations" ? (
        <section className="panel">
        <h2>Recommendations</h2>
        <button type="button" onClick={loadRecommendations}>
          Refresh Recommendations
        </button>
        <p className="note">Powered by: {usedGeminiForRecs ? "Gemini" : "Fallback recommender"}</p>
        <ul>
          {recommendations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
      ) : null}
    </main>
  );
}
