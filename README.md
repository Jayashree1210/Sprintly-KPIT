# Sprintly

Sprintly is a small Agile project-management application for organizing projects, user stories, and tasks. It combines a FastAPI JSON API with a Jinja2 dashboard and a persistent background workflow that generates project-structure health reports.

## Project Demonstration Video

The complete project demonstration, including the application walkthrough and API documentation, is available here:

[▶ Watch Sprintly Project Demonstration](https://drive.google.com/file/d/1VblaU0S_XA08AXunDUGs6BHl7F-Alkhk/view?usp=sharing)

**Video:** Full project walkthrough with voice narration.

## Features

- **Dashboard:** shows total projects, user stories, and tasks, along with recent projects and background jobs.
- **Project, story, and task management:** create, list, read, update, and delete records using the API and the dashboard interface. Stories belong to projects; tasks belong to stories.
- **Sprint health reports:** enqueue a report, view its status and result, and retry failed jobs. The report summarizes recorded projects, stories, and tasks, and identifies projects without stories and stories without tasks.
- **Responsive interface:** Bootstrap 5 styling with custom CSS and browser-side JavaScript using `fetch()` for API requests.
- **SQLite persistence:** project data and background job state are stored in the configured database.

The report measures the structure of the project hierarchy. The current models do not record sprint dates, task completion states, estimates, or velocity, so the report does not calculate those measures.

## Technology

- Python 3.13
- FastAPI and Uvicorn
- SQLAlchemy 2.x and SQLite
- Pydantic request and response schemas
- Jinja2 templates
- Bootstrap 5.3.3 stylesheet (loaded from jsDelivr), custom CSS, and vanilla JavaScript
- `python-dotenv` for optional `.env` configuration

The versions pinned in `requirements.txt` are:

| Package | Version |
| --- | --- |
| FastAPI | 0.168.1 |
| Uvicorn | 0.58.0 |
| Jinja2 | 3.1.6 |
| SQLAlchemy | 2.1.10 |
| python-multipart | 0.0.34 |
| python-dotenv | 1.2.4 |

Pydantic is used by the schemas and is installed as part of the FastAPI dependency set; it is not separately pinned in `requirements.txt`.

## Architecture

Sprintly is a single FastAPI application that serves both the HTML dashboard and the JSON API. The application registers project, user-story, task, and job routers, mounts the static assets, and adds the HTTP security headers. Its lifespan initializes the database and starts one asynchronous polling worker.

The browser UI is rendered from Jinja2 templates and uses vanilla JavaScript `fetch()` calls to the same API routes exposed to other clients. Request schemas validate API input; router handlers use SQLAlchemy sessions and services to persist changes in SQLite. The job service claims and processes health-report jobs, while the worker runs synchronous database operations in background threads so they do not block the API event loop.

## Setup and run on Windows

Run these commands in PowerShell. Python 3.13 is the documented development runtime.

```powershell
git clone https://github.com/Jayashree1210/Sprintly-KPIT.git
cd Sprintly-KPIT
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open the dashboard at <http://127.0.0.1:8000/>. FastAPI's interactive API documentation is available at <http://127.0.0.1:8000/docs>.

By default, the application uses the existing `sprintflow.db` file in the repository root. This legacy internal filename is intentionally unchanged; it is not the application brand. The optional `APP_NAME` and `DATABASE_URL` settings can be supplied as environment variables or through a root `.env` file. For example, a Windows SQLite URL uses forward slashes:

```powershell
$env:APP_NAME = "Sprintly"
$env:DATABASE_URL = "sqlite:///C:/path/to/Sprintly-KPIT/sprintflow.db"
```

On application startup, SQLAlchemy creates missing tables. The SQLite startup code also adds the nullable `jobs.result` column when it is absent from an existing `jobs` table. This is a narrow additive update, not a general migration system.

## Project structure

```text
Sprintly/
├── .gitignore
├── README.md
├── requirements.txt
├── sprintflow.db
└── app/
    ├── __init__.py
    ├── config.py
    ├── database.py
    ├── main.py
    ├── models/
    │   ├── __init__.py
    │   ├── job.py
    │   ├── project.py
    │   ├── task.py
    │   └── user_story.py
    ├── routers/
    │   ├── __init__.py
    │   ├── deps.py
    │   ├── jobs.py
    │   ├── projects.py
    │   ├── stories.py
    │   └── tasks.py
    ├── schemas/
    │   ├── __init__.py
    │   ├── common.py
    │   ├── job.py
    │   ├── project.py
    │   ├── task.py
    │   └── user_story.py
    ├── services/
    │   ├── __init__.py
    │   ├── jobs.py
    │   └── .gitkeep
    ├── workers/
    │   ├── __init__.py
    │   ├── background.py
    │   └── .gitkeep
    ├── templates/
    │   ├── base.html
    │   ├── dashboard.html
    │   ├── jobs/.gitkeep
    │   ├── projects/.gitkeep
    │   ├── stories/.gitkeep
    │   └── tasks/.gitkeep
    └── static/
        ├── css/
        │   ├── style.css
        │   └── .gitkeep
        └── js/
            ├── app.js
            └── .gitkeep
```

The nested template directories are placeholders; the implemented interface is rendered by `base.html` and `dashboard.html`.

The main directories are organized by responsibility:

| Path | Purpose |
| --- | --- |
| `app/models/` | SQLAlchemy entities and database relationships. |
| `app/schemas/` | Pydantic request and response schemas, including shared text validation. |
| `app/routers/` | FastAPI endpoints grouped by projects, stories, tasks, and jobs. |
| `app/services/` | Job persistence, report construction, claiming, and retry operations. |
| `app/workers/` | The asynchronous background polling loop. |
| `app/templates/` | Jinja2 base layout and dashboard. Nested entity-template directories are placeholders. |
| `app/static/css/`, `app/static/js/` | Dashboard styling and browser-side API/UI behavior. |

`sprintflow.db` is a local runtime database file and is ignored by Git; the application continues to use that existing path to preserve stored data.

## Data model and relationships

The SQLAlchemy models map to the `projects`, `user_stories`, `tasks`, and `jobs` tables. All four entities inherit the shared `created_at` and `updated_at` timestamp fields.

```mermaid
erDiagram
    PROJECT ||--o{ USER_STORY : owns
    USER_STORY ||--o{ TASK : contains

    PROJECT {
        INTEGER id PK
        VARCHAR name
        TEXT description
        DATETIME created_at
        DATETIME updated_at
    }

    USER_STORY {
        INTEGER id PK
        INTEGER project_id FK
        VARCHAR title
        TEXT description
        DATETIME created_at
        DATETIME updated_at
    }

    TASK {
        INTEGER id PK
        INTEGER user_story_id FK
        VARCHAR title
        TEXT description
        DATETIME created_at
        DATETIME updated_at
    }

    JOB {
        INTEGER id PK
        VARCHAR job_type
        VARCHAR status
        INTEGER attempt_count
        INTEGER max_attempts
        TEXT last_error
        JSON result
        DATETIME completed_at
        DATETIME created_at
        DATETIME updated_at
    }
```

`Job` is independent of the project hierarchy and has no foreign keys to the other entities. `description`, `last_error`, `result`, and `completed_at` are nullable. Project-to-story and story-to-task foreign keys are non-null and use `ON DELETE CASCADE`.

| Entity / table | Important fields | Relationships and constraints |
| --- | --- | --- |
| `Project` / `projects` | `id` (primary key), `name` (`String(200)`, required), `description` (nullable), `created_at`, `updated_at` | Owns an ordered collection of user stories. The database rejects blank names. |
| `UserStory` / `user_stories` | `id` (primary key), `project_id` (foreign key), `title` (`String(200)`, required), `description` (nullable), `created_at`, `updated_at` | Belongs to one project; owns an ordered collection of tasks. The database rejects blank titles. |
| `Task` / `tasks` | `id` (primary key), `user_story_id` (foreign key), `title` (`String(200)`, required), `description` (nullable), `created_at`, `updated_at` | Belongs to one user story. The database rejects blank titles. |
| `Job` / `jobs` | `id` (primary key), `job_type`, `status`, `attempt_count`, `max_attempts`, `last_error`, `result` (JSON), `completed_at`, `created_at`, `updated_at` | Not related to a project by a foreign key. Database checks constrain statuses and attempt counts. |

SQLAlchemy relationships also use `delete-orphan` cascades for project-to-story and story-to-task ownership. SQLite foreign-key enforcement is enabled on each database connection. Deleting a project therefore cascades to its stories and their tasks; deleting a story cascades to its tasks.

The `Job` status is stored as a string and is constrained to `pending`, `processing`, `completed`, or `failed`. The database enforces `attempt_count >= 0`, `max_attempts >= 1`, and `attempt_count <= max_attempts`. The application defaults `attempt_count` to `0` and `max_attempts` to `3`.

## API

The JSON API is mounted at the application root. The dashboard is `GET /`; the API routes are:

### Projects

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/projects` | List projects. |
| `POST` | `/projects` | Create a project. Body: `name`, optional `description`. |
| `GET` | `/projects/{project_id}` | Get one project. |
| `PUT` | `/projects/{project_id}` | Replace project fields. `name` is required; omitted `description` is cleared. |
| `DELETE` | `/projects/{project_id}` | Delete a project and cascade-delete its stories and tasks. |

### User stories

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/projects/{project_id}/stories` | List stories in a project. |
| `POST` | `/projects/{project_id}/stories` | Create a story under a project. Body: `title`, optional `description`. |
| `GET` | `/stories` | List all stories. |
| `GET` | `/stories/{story_id}` | Get one story. |
| `PUT` | `/stories/{story_id}` | Replace story fields; body requires `title` and accepts `description` and optional `project_id`. |
| `DELETE` | `/stories/{story_id}` | Delete a story and cascade-delete its tasks. |

### Tasks

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/stories/{story_id}/tasks` | List tasks in a story. |
| `POST` | `/stories/{story_id}/tasks` | Create a task under a story. Body: `title`, optional `description`. |
| `GET` | `/tasks` | List all tasks. |
| `GET` | `/tasks/{task_id}` | Get one task. |
| `PUT` | `/tasks/{task_id}` | Replace task fields; body requires `title` and accepts `description` and optional `user_story_id`. |
| `DELETE` | `/tasks/{task_id}` | Delete a task. |

### Background jobs and reports

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/jobs` | Create a generic pending job. Body: `job_type`, optional `max_attempts` (defaults to 3). The worker only executes `sprint_health_rollup` jobs. |
| `POST` | `/jobs/sprint-health-report` | Enqueue a sprint health report with a maximum of 3 attempts. |
| `GET` | `/jobs` | List jobs. |
| `GET` | `/jobs/{job_id}` | Get job status, attempts, error, timestamps, and result. |
| `PUT` | `/jobs/{job_id}` | Change `max_attempts` on a pending job. Worker-controlled fields cannot be set through this route. |
| `POST` | `/jobs/{job_id}/retry` | Retry a failed job, resetting its attempt count and clearing its prior error and result. |
| `DELETE` | `/jobs/{job_id}` | Delete a job record. |

Create and update schemas reject extra fields, trim required text, and enforce field lengths. Path identifiers must be positive integers. Successful creates return `201` (the dedicated report enqueue endpoint returns `202`); deletes return `204`. Missing resources return `404`, and invalid or constraint-violating requests return client errors.

## Background worker and report behavior

The FastAPI lifespan initializes the database and starts one asynchronous polling worker. It polls approximately every two seconds, stops when application shutdown is requested, and runs its synchronous SQLAlchemy operations through `asyncio.to_thread` so those operations do not block the API event loop.

The worker selects pending `sprint_health_rollup` jobs and claims each with a conditional database update. A successful claim sets the status to `processing` and increments `attempt_count`, preventing competing worker instances from claiming the same pending row. Only `sprint_health_rollup` jobs are processed by this worker; a generic job with another type is not executed. The report then records:

- Overall project, story, and task totals.
- Average tasks per story.
- Projects without stories and stories without tasks.
- A per-project breakdown and observations, including a generated timestamp and summary.

The JSON result contains `generated_at`, `summary`, `totals`, `average_tasks_per_story`, `observations`, and per-project results. On success, the worker stores the output in `Job.result`, sets the status to `completed`, and records `completed_at`. On an exception, it records `last_error` and returns the job to `pending` while attempts remain; after the configured maximum, it sets the status to `failed`. The sprint health report endpoint uses three maximum attempts. Manual retry of a failed job resets the attempt count and clears its previous error and result.

```mermaid
flowchart TD
    Project[Project] --> Story[User Story]
    Story --> Task[Task]

    Client[Dashboard or API client] --> Enqueue["POST /jobs/sprint-health-report"]
    Enqueue --> Pending["Persistent job: pending"]
    Pending --> Claim["Worker conditionally claims job<br/>status = processing; increment attempt_count"]
    Claim --> Build["Build report from projects, stories, and tasks"]
    Build --> Success{Report succeeds?}
    Success -->|Yes| Complete["Store JSON result; status = completed"]
    Success -->|No| Budget{Attempts remain?}
    Budget -->|Yes| Retry["Record last_error; status = pending"]
    Retry --> Pending
    Budget -->|No| Failed["Record last_error; status = failed"]
    Failed --> ManualRetry["POST /jobs/{job_id}/retry<br/>Reset attempt count, error, and result"]
    ManualRetry --> Pending
```

Job records are persistent, but this implementation does not recover a job left in `processing` if the server process terminates during execution. There is one worker in the API process, not a separate distributed queue or worker service.

## Security considerations

Implemented safeguards include:

- **Input validation:** Pydantic schemas constrain project names and story/task titles to 1-200 characters and job types to 1-100 characters, trim required text, normalize blank optional descriptions to `null`, validate positive path identifiers, require `max_attempts` to be positive, and reject fields not allowed by each schema. Update routes assign only accepted schema fields.
- **Database integrity:** SQLAlchemy ORM operations are used for persistence. SQLite foreign-key enforcement is enabled on each database connection, and project/story foreign keys use database cascades.
- **Error handling:** Missing records return `404`. Database integrity failures are rolled back and returned as a generic `400` response rather than exposing the underlying constraint detail. Background worker exceptions are logged and saved in `last_error`; this value is also part of the job API response.
- **Template and browser output:** Jinja2 HTML templates auto-escape rendered values. The dashboard JavaScript also escapes dynamic values before inserting them into HTML.
- **Background jobs:** A conditional update claims pending report jobs and increments the attempt counter. Retries are bounded by `max_attempts`; exhausted jobs become `failed` and can be manually retried.
- **HTTP security headers:** Middleware adds these response headers:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: camera=(), microphone=(), geolocation=()`

Authentication, role-based access control (RBAC), rate limiting, and production HTTPS configuration are **not implemented**. The app does not provide user accounts or per-user data isolation, so its routes are not access-controlled. The Bootstrap stylesheet is loaded from jsDelivr and the current template does not specify Subresource Integrity metadata.

## Design decisions and trade-offs

- A single Jinja2 dashboard provides the interface while JavaScript `fetch()` calls the same CRUD and job APIs used by other clients.
- SQLite and SQLAlchemy keep local setup lightweight. SQLite is appropriate for this assignment, but does not provide the scaling and multi-worker behavior expected of a production queue or database.
- The worker is an in-process poller using a conditional update for job claiming. Job state survives restarts, but there is no lease or recovery mechanism for jobs stranded in `processing`.
- The report is global across the recorded project hierarchy. It reports structural completeness rather than sprint progress because the models contain no completion state, sprint dates, or estimation fields.
- Startup performs `create_all` and one additive SQLite update for `jobs.result`; a migration framework is not included.

## AI usage disclosure

AI assistance was used during development for implementation support and documentation. The implementation was reviewed against the source code and tested with Python syntax/import checks and browser smoke tests covering the dashboard, CRUD interactions, report generation, and retry flow. AI assistance does not replace independent review of the code or its suitability for a production environment.

## Future improvements

- Add authentication, role-based access control, and per-user or per-team project ownership.
- Add rate limiting and production HTTPS configuration at the deployment boundary.
- Model sprints, task states, estimates, and due dates to support progress and velocity reporting.
- Add a migration tool such as Alembic and recover or requeue stale `processing` jobs.
- Add automated API, worker, and browser tests and run them in continuous integration.
- Add pagination and filtering for larger project and job lists.
- Consider a dedicated queue/worker service and a server-managed Bootstrap asset policy for production.

## Conclusion

Sprintly provides a compact project, user-story, and task workflow with a browser dashboard, a documented JSON API, and persistent background health reports. This README describes the current implementation and its limitations; production use should wait until the deferred access-control, rate-limiting, and HTTPS measures are addressed.
