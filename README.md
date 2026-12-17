# Sprintly

Sprintly is a small Agile project-management application for organizing projects, user stories, and tasks. It combines a FastAPI JSON API with a Jinja2 dashboard and a persistent background workflow that generates project-structure health reports.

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

## Setup and run on Windows

Run these commands in PowerShell from the repository root. Python 3.13 and the Python launcher (`py`) must be installed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open the dashboard at <http://127.0.0.1:8000/>. FastAPI's interactive API documentation is available at <http://127.0.0.1:8000/docs>.

By default, the application uses the existing `sprintflow.db` file in the repository root. The database filename is intentionally retained to preserve the existing database and its records. The optional `APP_NAME` and `DATABASE_URL` settings can be supplied as environment variables or through a root `.env` file. For example, a Windows SQLite URL uses forward slashes:

```powershell
$env:APP_NAME = "Sprintly"
$env:DATABASE_URL = "sqlite:///C:/path/to/Sprintly/sprintflow.db"
```

On application startup, SQLAlchemy creates missing tables. The current SQLite startup code also adds the nullable `jobs.result` column when it is absent from an existing `jobs` table; this is a narrow additive update, not a general migration system.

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

## Data model and relationships

All four entities use the shared `created_at` and `updated_at` timestamp fields.

| Entity | Important fields | Relationships and constraints |
| --- | --- | --- |
| `Project` | `id`, `name`, `description` | Owns an ordered collection of user stories. A project name cannot be blank. |
| `UserStory` | `id`, `project_id`, `title`, `description` | `project_id` is a non-null foreign key to `projects.id` with `ON DELETE CASCADE`. A story belongs to one project and owns an ordered collection of tasks. A story title cannot be blank. |
| `Task` | `id`, `user_story_id`, `title`, `description` | `user_story_id` is a non-null foreign key to `user_stories.id` with `ON DELETE CASCADE`. A task belongs to one story. A task title cannot be blank. |
| `Job` | `id`, `job_type`, `status`, `attempt_count`, `max_attempts`, `last_error`, `result`, `completed_at` | Independent of the project hierarchy. `result` stores the report as JSON. Database checks constrain allowed statuses and attempt counts. |

SQLAlchemy relationships also use `delete-orphan` cascades for project-to-story and story-to-task ownership. SQLite foreign-key enforcement is enabled on database connections. Deleting a project therefore cascades to its stories and their tasks; deleting a story cascades to its tasks. Jobs are not linked to projects by a foreign key.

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

The worker selects pending `sprint_health_rollup` jobs and claims each with a conditional database update. A successful claim sets the status to `processing` and increments `attempt_count`, preventing competing worker instances from claiming the same pending row. The report then records:

- Overall project, story, and task totals.
- Average tasks per story.
- Projects without stories and stories without tasks.
- A per-project breakdown and observations, including a generated timestamp and summary.

On success, the worker stores the output in `Job.result`, sets the status to `completed`, and records `completed_at`. On an exception, it records `last_error` and returns the job to `pending` while attempts remain; after the configured maximum, it sets the status to `failed`. Manual retry resets the attempt count and allows a fresh attempt budget.

Job records are persistent, but this implementation does not recover a job left in `processing` if the server process terminates during execution. There is one worker in the API process, not a separate distributed queue or worker service.

## Security considerations

Implemented safeguards include:

- **Input validation and mass-assignment protection:** Pydantic request schemas validate and constrain fields, trim required text, and reject fields not explicitly allowed by each schema. Path identifiers are validated as positive integers, and update routes assign only the fields accepted by their schemas.
- **Database integrity:** Database access uses SQLAlchemy ORM operations, and SQLite foreign-key enforcement is enabled for each database connection.
- **Error handling and output escaping:** Missing records return `404` responses, and database constraint violations are rolled back and returned as generic `400` responses. Jinja2 escapes values rendered in HTML templates by default. Background job exceptions are logged and recorded; retryable failures return to the pending state, and exhausted jobs are marked failed.
- **HTTP response headers:** Responses pass through middleware that sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.

Authentication, role-based access control (RBAC), rate limiting, and production HTTPS configuration are **not implemented**. The app does not provide user accounts or per-user data isolation, so do not expose it publicly or treat its routes as access-controlled. The Bootstrap stylesheet is loaded from jsDelivr and the current template does not specify Subresource Integrity metadata.

## Design decisions and trade-offs

- A single Jinja2 dashboard provides the interface while JavaScript `fetch()` calls the same CRUD and job APIs used by other clients.
- SQLite and SQLAlchemy keep local setup lightweight. SQLite is appropriate for this assignment, but does not provide the scaling and multi-worker behavior expected of a production queue or database.
- The worker is an in-process poller using a conditional update for job claiming. Job state survives restarts, but there is no lease or recovery mechanism for jobs stranded in `processing`.
- The report is global across the recorded project hierarchy. It reports structural completeness rather than sprint progress because the models contain no completion state, sprint dates, or estimation fields.
- Startup performs `create_all` and one additive SQLite update for `jobs.result`; a migration framework is not included.

## AI usage disclosure

AI assistance was used during development for implementation support and documentation. The implementation was reviewed against the source code and tested with Python syntax/import checks and browser smoke tests covering the dashboard, CRUD interactions, report generation, and retry flow. AI assistance does not replace independent review of the code or its suitability for a production environment.

## Future improvements

- Add authentication, authorization, and per-user or per-team project ownership.
- Model sprints, task states, estimates, and due dates to support progress and velocity reporting.
- Add a migration tool such as Alembic and recover or requeue stale `processing` jobs.
- Add automated API, worker, and browser tests and run them in continuous integration.
- Add pagination and filtering for larger project and job lists.
- Consider a dedicated queue/worker service and a server-managed Bootstrap asset policy for production.
