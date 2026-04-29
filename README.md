# AI-powered CV generator

This project is a small full-stack app:

- **Backend (FastAPI):** saves your profile and job analysis in a database, calls OpenAI to tailor your CV, exports PDF/Markdown.
- **Frontend (Streamlit):** web UI where you enter your email, edit your profile, paste a job URL, generate and download your CV.

You run **two processes** on your machine: the API (port **8000**) and the Streamlit UI (port **8501**). You also need **PostgreSQL**; this repo uses **Docker** so you do not have to install Postgres manually.

---

## What you need before you start

| Requirement | Why |
|-------------|-----|
| **Python 3.11 or newer** | Runs the API and Streamlit. Check with `python3 --version`. |
| **Docker** | Starts PostgreSQL in a container. [Install Docker Desktop](https://docs.docker.com/get-docker/) (Windows/Mac) or Docker Engine (Linux). |
| **OpenAI API key** | Powers CV generation. Create one at [OpenAI API keys](https://platform.openai.com/api-keys). |
| **Terminal** | You will copy-paste a few commands. |

**Time:** about **15 minutes** the first time (install + first run).

---

## Setup (do these steps in order)

### Step 1 — Open a terminal in the project folder

Every command below assumes your current directory is the **project root**: the folder that contains `backend/`, `frontend/`, `requirements.txt`, and `docker-compose.yml`.

```bash
cd /path/to/cv-builder
```

*(Replace `/path/to/cv-builder` with the real path on your computer.)*

---

### Step 2 — Create a virtual environment and install packages

A **virtual environment** keeps this project’s Python packages separate from your system Python.

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (Command Prompt or PowerShell):**

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

After `activate`, your prompt often starts with `(.venv)`. **Leave this terminal open** for the next steps, or run `source .venv/bin/activate` (Linux/macOS) / `.venv\Scripts\activate` (Windows) again whenever you open a new terminal in this project.

If `pip install` times out, retry:

```bash
pip install -r requirements.txt --default-timeout=100
```

---

### Step 3 — Create your `.env` file

The API reads secrets from a file named **`.env`** in the project root (same folder as `requirements.txt`).

1. Copy the example file:

   ```bash
   cp env.example .env
   ```

2. Open **`.env`** in a text editor.

3. Set your OpenAI key (required):

   ```bash
   OPENAI_API_KEY=sk-...your-real-key...
   ```

4. Leave **`DATABASE_URL`** as-is unless you changed the Postgres port in `docker-compose.yml` (see [Troubleshooting](#troubleshooting)). The default points at `127.0.0.1:5435`, which matches the Docker setup in this repo.

5. Optional — change the OpenAI model (default is `gpt-4o-mini`):

   ```bash
   OPENAI_MODEL=gpt-4o-mini
   ```

Save the file. **Never commit `.env`** to git (it should stay private).

---

### Step 4 — Start PostgreSQL with Docker

The app stores sessions and profiles in **PostgreSQL**. This repo runs Postgres inside Docker so you do not need to install Postgres on your OS.

1. **Start the Docker app** (Docker Desktop on Windows/Mac, or ensure the Docker daemon is running on Linux).

2. From the **project root**, run:

   ```bash
   ./scripts/docker-postgres.sh
   ```

3. Wait until the script finishes without errors. The database listens on host port **5435** (mapped from port 5432 inside the container).

If you see **password authentication failed** or old credentials, reset this project’s database volume (this **deletes only this app’s** Docker DB data):

```bash
./scripts/docker-postgres.sh --reset
```

If Docker says the **port is already in use**, another program is using **5435**. Edit `docker-compose.yml` and change the left side of the port mapping (e.g. `5436:5432`), then set `DATABASE_URL` in `.env` to use that same host port (e.g. `...@127.0.0.1:5436/cvbuilder`). Run the docker script again.

---

### Step 5 — Start the API (first terminal)

Stay in the project root with the venv **activated**, then run:

**Linux / macOS:**

```bash
./run_api.sh
```

**Or manually:**

```bash
export PYTHONPATH="$(pwd)"    # Windows PowerShell: $env:PYTHONPATH = (Get-Location).Path
python3 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Important:** Start the API from the folder that **contains** `backend/`, not from inside `backend/`. Otherwise you may see `ModuleNotFoundError: No module named 'backend'`.

Wait until you see that the server is running. Then check:

- **API docs:** http://127.0.0.1:8000/docs  
- **Health (includes DB check):** http://127.0.0.1:8000/health  

Leave this terminal open.

---

### Step 6 — Start the Streamlit UI (second terminal)

Open a **new** terminal, go to the project root, activate the venv again, and run:

**Linux / macOS:**

```bash
cd /path/to/cv-builder
source .venv/bin/activate
./run_streamlit.sh
```

**Windows — Command Prompt:**

```bat
cd C:\path\to\cv-builder
.venv\Scripts\activate
set PYTHONPATH=%CD%
streamlit run frontend/app.py --browser.gatherUsageStats false
```

**Windows — PowerShell:**

```powershell
cd C:\path\to\cv-builder
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Get-Location).Path
streamlit run frontend/app.py --browser.gatherUsageStats false
```

Set `PYTHONPATH` to the project root so imports work. On Linux/macOS, `./run_streamlit.sh` sets this for you. Streamlit prints a URL — usually **http://localhost:8501**. Open it in your browser.

If the API is not on `http://127.0.0.1:8000`, set this before starting Streamlit:

```bash
export CV_API_URL="http://127.0.0.1:8000"
```

---

### Step 7 — Use the app

1. Enter the **email** you use on your CV profile and click **Continue**. The app loads saved data from the server if that email exists in the database; otherwise you start a new session.  
2. Fill in **Profile**, add a **job URL**, then **Generate** and preview your CV.  

---

## Troubleshooting

| Problem | What to try |
|--------|--------------|
| `No venv at .venv` | Run Step 2 again to create `.venv` and install dependencies. |
| `ModuleNotFoundError: No module named 'backend'` | Run commands from the **project root** (parent of `backend/`), not from inside `backend/`. Use `./run_api.sh` or set `PYTHONPATH` to the project root. |
| `password authentication failed for user "cvbuilder"` | Postgres credentials or port do not match. Use `./scripts/docker-postgres.sh --reset` and ensure `.env` `DATABASE_URL` matches `docker-compose.yml` host port (default **5435**). |
| `port is already allocated` (Docker) | Change the host port in `docker-compose.yml` and update `DATABASE_URL` in `.env` to the same port. |
| Streamlit cannot reach the API | Start the API first (Step 5). Check http://127.0.0.1:8000/health. Set `CV_API_URL` if the API runs on another host/port. |
| Job URL analyze fails | Some sites block scrapers or need JavaScript. Try another posting URL; invalid URLs return HTTP 400; network issues may return 502. |

---

## API reference (short)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/profile` | Store profile JSON keyed by `session_id` |
| POST | `/analyze-job` | Scrape job URL; optional `?session_id=` to cache |
| POST | `/generate-cv` | Tailor CV with OpenAI |
| GET | `/export-pdf?session_id=` | Download PDF |
| GET | `/export-markdown?session_id=` | Download Markdown |
| GET | `/cv-versions?session_id=` | List saved CV versions |
| POST | `/save-cv-edit?session_id=` | Save edited CV JSON body |
| GET | `/workspace/by-email?email=` | Latest workspace for that profile email |
| POST | `/session/restore` | Restore profile/job/CV into API memory (optional) |

Full interactive docs: http://127.0.0.1:8000/docs (when the API is running).

---

## Project layout

```
cv-builder/
  backend/
    main.py
    db/           # SQLAlchemy + PostgreSQL models
    routes/       # profile, job, cv, session, workspace
    services/     # workspace_repository (DB access)
    models/       # Pydantic schemas
  frontend/
    app.py        # Streamlit UI
  utils/
    scraper.py
    ai_generator.py
    pdf_generator.py
  docker-compose.yml
  scripts/docker-postgres.sh
  env.example     # copy to .env
  requirements.txt
```

---

## Notes

- **Storage:** Data lives in **PostgreSQL**. The UI asks for your **email** at login and loads your workspace from the API (no local workspace file in the browser).  
- **CORS** defaults to `*`; set `CORS_ORIGINS` to a comma-separated list to restrict origins in production.  
- Telemetry and Streamlit usage-stats email prompts are reduced via `.streamlit/config.toml` and `run_streamlit.sh`.
# cv-builder
