# AI-powered Smart Complaint and Civic Issue Management System

A full-stack civic grievance platform where citizens report municipal problems
(potholes, garbage, water, street lights, safety, ...) and **AI automatically
classifies, prioritises, routes and de-duplicates** each report. Officials work
the resulting queue from an admin console with SLAs, dashboards, a city map and
printable reports.

Built with **Python + Streamlit + MySQL/SQLite + scikit-learn + PyTorch +
OpenCV**.

---

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Architecture](#architecture)
4. [Project structure](#project-structure)
5. [Quick start](#quick-start)
6. [Database configuration](#database-configuration)
7. [AI models](#ai-models)
8. [Using the app](#using-the-app)
9. [Testing](#testing)
10. [Troubleshooting](#troubleshooting)

---

## Features

**Citizen side**

- Register / sign in (PBKDF2-hashed passwords, role based access).
- File a complaint with description, category, address, GPS coordinates and a photo.
- Live **AI preview** before submission: predicted category + confidence,
  sentiment, urgency score with reasons, detected keywords, image-quality check
  and possible duplicates.
- Track complaints, view the resolution timeline, upvote, and leave feedback.

**Official / admin side**

- Officer console to action complaints: change status, re-assign department,
  adjust priority, add notes, view photo evidence.
- SLA tracking and an overdue queue.
- User and department management (admin only).

**AI / analytics**

- **Category classification** — TF-IDF + LogisticRegression (scikit-learn) with a
  keyword heuristic fallback; an optional **PyTorch LSTM** model as a second opinion.
- **Priority / urgency engine** — blends category severity, urgency keywords,
  sentiment and community attention into a 0-100 score and a Low→Critical level,
  which sets the SLA (6 h critical → 7 days low).
- **Sentiment analysis** — offline lexicon model with negation/intensifier handling.
- **Duplicate detection** — TF-IDF cosine similarity + geographic radius over
  open complaints.
- **Image analysis (OpenCV)** — blur, brightness and resolution checks plus
  assistive scene cues.
- **Geolocation** — coordinates stored per complaint, rendered on an interactive
  PyDeck city map; optional OpenStreetMap geocoding.
- Dashboards (trend, category, priority, status), CSV export and PDF reports.

---

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ (verified on 3.14) |
| UI | Streamlit, PyDeck, Altair |
| Data | pandas, NumPy |
| Database | **MySQL 8** (primary), SQLite (zero-config fallback) |
| ML / NLP | scikit-learn, joblib, NLTK (optional) |
| Deep learning | PyTorch (CPU) — optional |
| Computer vision | OpenCV |
| Reports | fpdf2 |
| Geocoding | OpenStreetMap Nominatim (optional) |
| Testing | pytest + Streamlit AppTest |

---

## Architecture

```
Citizen / Official browser
        │
        ▼
Streamlit UI  ── app.py + pages/*.py  ── src/ui.py (layout, auth, badges)
        │
        ▼
Business logic ── src/services.py, src/auth.py
        │
        ▼
AI engine ── src/ai_engine.py
   ├── classifier.py   (TF-IDF + LogisticRegression, heuristic fallback)
   ├── deep_model.py   (PyTorch LSTM, optional)
   ├── priority.py     (rule/score based urgency + SLA)
   ├── nlp.py          (cleaning, tokens, sentiment)
   ├── dedupe.py       (cosine similarity + geo radius)
   ├── image_analysis.py (OpenCV quality + cues)
   └── geo.py          (haversine + optional geocoding)
        │
        ▼
Persistence ── src/database.py (MySQL via PyMySQL, or SQLite) + src/schema.py
```

The AI layer is intentionally **explainable** — every prediction can be traced
back to keywords, sentiment and score components, which matters for government
accountability.

---

## Project structure

```
smart civic/
├── app.py                     # entry point (home + sign in / register)
├── pages/
│   ├── 1_File_Complaint.py    # report an issue with live AI analysis
│   ├── 2_Track_Complaints.py  # filter, timeline, upvote, feedback
│   ├── 3_Dashboard.py         # analytics
│   ├── 4_Admin_Console.py     # officer/admin tools
│   ├── 5_City_Map.py          # geolocated complaints
│   └── 6_Reports.py           # CSV / PDF exports
├── src/
│   ├── ai_engine.py           # AI facade
│   ├── auth.py                # registration, login, hashing
│   ├── bootstrap.py           # schema + demo data on first run
│   ├── classifier.py          # category classifier
│   ├── config.py              # settings + .env loader
│   ├── constants.py           # categories, departments, workflow
│   ├── database.py            # MySQL/SQLite abstraction
│   ├── deep_model.py          # PyTorch LSTM
│   ├── dedupe.py              # duplicate detection
│   ├── geo.py                 # distance / geocoding
│   ├── image_analysis.py      # OpenCV checks
│   ├── nlp.py                 # text cleaning + sentiment
│   ├── priority.py            # urgency engine
│   ├── schema.py              # DDL + seeding
│   ├── services.py            # complaints, updates, analytics
│   └── ui.py                  # Streamlit helpers
├── scripts/
│   ├── generate_dataset.py    # build the labelled dataset
│   ├── init_db.py             # create / reset the database
│   ├── train_models.py        # train sklearn (+ PyTorch) models
│   ├── reset_mysql_root.ps1   # recover a lost MySQL root password
│   ├── run_app.ps1 / run_app.bat
├── data/
│   ├── complaints_dataset.csv # synthetic labelled training data
│   ├── models/                # trained artifacts
│   └── uploads/               # complaint photos
├── tests/                     # pytest + AppTest suites
├── requirements.txt
├── .env.example
└── README.md
```

---

## Quick start

### 1. Install dependencies

```powershell
py -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

PyTorch ships separate CPU wheels — install it with:

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

(TensorFlow has no Python 3.14 wheel, so PyTorch is the deep-learning backend
here. The whole app works without PyTorch — it simply skips the LSTM model.)

### 2. Configure

```powershell
copy .env.example .env
```

The defaults run out of the box using SQLite. To use MySQL, edit `.env`.

### 3. Initialise the database and train the models

```powershell
python -m scripts.generate_dataset      # writes data/complaints_dataset.csv
python -m scripts.train_models          # trains sklearn (+ LSTM)
python -m scripts.init_db               # creates schema + demo data
```

### 4. Run

```powershell
python -m streamlit run app.py
```

…or simply double-click `scripts\run_app.bat` (creates the venv, installs
dependencies, trains models and launches).

Default accounts:

| Role | E-mail | Password |
|---|---|---|
| Admin | `admin@smartcivic.gov` | `Admin@123` |
| Official | `official@smartcivic.gov` | `Official@123` |
| Citizen | `citizen@smartcivic.gov` | `Citizen@123` |

---

## Database configuration

`.env` controls everything:

```ini
DB_BACKEND=auto            # auto | mysql | sqlite
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=yourpassword
MYSQL_DATABASE=smart_civic
SQLITE_PATH=data/civic.db
ALLOW_DB_FALLBACK=true
```

- `auto` (default) tries MySQL, and if it cannot connect, transparently uses
  SQLite and tells you so in the sidebar — the app never just crashes.
- `mysql` forces MySQL and errors loudly if unreachable.
- `sqlite` always uses the local file.

The same SQL runs on both engines; `src/schema.py` translates the handful of
MySQL-specific fragments for SQLite, so the schema stays identical.

**Create the database**: nothing to do — the app connects to the server, runs
`CREATE DATABASE IF NOT EXISTS smart_civic`, then creates the tables and seeds
the departments and demo data on first launch. `python -m scripts.init_db --reset`
rebuilds it from scratch.

### MySQL schema

```
users(user_id, name, email, phone, password_hash, salt, role, created_at)
departments(dept_id, name, email, head, category)
complaints(complaint_id, user_id, title, description, category,
           predicted_category, category_confidence, department_id,
           priority, priority_score, sentiment, sentiment_score, status,
           latitude, longitude, address, image_path, image_quality,
           duplicate_of, upvotes, sla_hours, due_at,
           created_at, updated_at, resolved_at, resolution_note)
complaint_updates(update_id, complaint_id, status, note, updated_by, updated_at)
feedback(feedback_id, complaint_id, user_id, rating, comment, created_at)
```

---

## AI models

| Model | File | Notes |
|---|---|---|
| Category classifier | `data/models/category_classifier.joblib` | TF-IDF (1-2 gram) + LogisticRegression; also learns a priority model |
| LSTM classifier | `data/models/category_lstm.pt` | Embedded + bidirectional LSTM, mean-pooled, CPU trained |

`python -m scripts.train_models --no-deep` trains only the scikit-learn model.
`--epochs N` controls the LSTM training length.

If no model is present the app falls back to a keyword heuristic, so filing and
routing still work.

---

## Using the app

1. **File a complaint** → describe the issue, let the AI decide the category
   (or pick one), pin the location, attach a photo, press **Analyse with AI**,
   review the analysis, then **Submit**.
2. **Track complaints** → filter, follow the status timeline, upvote, rate
   resolved issues.
3. **Dashboard** → trends, category/priority/status breakdowns, SLA breaches.
4. **Admin console** (officials/admins) → action complaints, assign departments,
   manage users.
5. **City map** → every geolocated complaint, coloured by priority.
6. **Reports** → CSV export and generated PDFs.

---

## Mobile use

The UI is responsive: below ~640&nbsp;px wide, multi-column form panes stack to
full width, summary-metric strips reflow two-per-row, tap targets grow to ~44&nbsp;px
and the navigation sidebar starts collapsed so content fills the screen. The
same app therefore works on a phone browser with no separate build.

**Open it on your phone (same Wi-Fi):**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_app_mobile.ps1
```

The script binds Streamlit to all network interfaces and prints the LAN URL, e.g.
`http://192.168.1.20:8501` — open that address on the phone. If the phone cannot
connect, allow the port once from an **Administrator** PowerShell:

```powershell
New-NetFirewallRule -DisplayName 'Smart Civic' -Direction Inbound -LocalPort 8501 -Protocol TCP -Action Allow
```

Because the app is a normal web page, citizens can also **take a photo with the
phone camera** directly from the file-upload control and pin their location from
the map. For a home-screen icon, use the browser's *Add to Home screen* option.

> Want a truly native installable app (offline, background notifications)? That
> would need a separate client (React Native / Flutter / a PWA wrapper) talking
> to this same Python database and AI layer — say the word and it can be added,
> but the responsive web app already covers day-to-day phone use.

---

## Testing

```powershell
python -m pytest -q
```

The suite covers NLP/sentiment, the priority engine, geo maths, the full
database + service layer (on SQLite) and the classifier. `tests/test_app_smoke.py`
boots every Streamlit page with `AppTest` and also drives the *file a complaint*
and *generate PDF* flows.

---

## Troubleshooting

**MySQL: `Access denied for user 'root'@'localhost'`**
The install created a root password that is no longer known. Reset it with an
elevated PowerShell window:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\reset_mysql_root.ps1
```

It temporarily starts MySQL with `--skip-grant-tables`, sets the password you
type, and restarts the `MySQL80` service. Then put the password in `.env`.
Until then, leave `DB_BACKEND=auto` and the app runs on SQLite.

**`OSError: [WinError 1114] ... c10.dll` when importing torch**
The PyTorch wheels need a recent *Microsoft Visual C++ Redistributable*
(`VCRUNTIME140_THREADS.dll`, `MSVCP140_ATOMIC_WAIT.dll`). Install the latest
"Visual Studio 2015-2022 Redistributable (x64)" from Microsoft, or, without
admin rights, copy those DLLs next to the torch libraries in
`…\Python3xx\Lib\site-packages\torch\lib\`. The app runs fine without PyTorch either way.

**`mysql-connector-python` crashes on Python 3.14**
Its C extension can fault on 3.14; this project uses the pure-Python **PyMySQL**
driver by default, so install that (`pip install PyMySQL`).

**Ports** — the app serves on `http://localhost:8501` by default.

---

## Version control

```powershell
git init
git add .
git commit -m "Initial commit: AI-powered smart civic complaint system"
```

`.gitignore` already excludes `.env`, the SQLite file, uploads and model
artifacts.
