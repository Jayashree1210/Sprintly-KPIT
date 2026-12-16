# SprintFlow

Agile project management tool for the KPIT Technologies full-stack internship assignment.

This repository currently contains the approved folder layout only. Application code is not implemented yet.

## Overview

SprintFlow is a server-rendered SaaS-style dashboard for planning work as projects, user stories, and tasks. Data is stored in SQLite through SQLAlchemy. One asynchronous background workflow will track job status, failures, and retries.

## Tech stack

- Python 3.13
- FastAPI
- Jinja2 templates
- Bootstrap 5
- SQLAlchemy
- SQLite
- Uvicorn

## Hierarchy

Work is stored in this order. A parent owns its children, and deleting a parent removes those children.

1. Project
2. User Story
3. Task

Background jobs are stored separately from that hierarchy. A job records status, attempt count, and the last error so a failed run can be retried.

## Setup

Planned once the application exists:

1. Create and activate a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Start the app so SQLite can create its database file at runtime.

## Run

Planned command:

```bash
uvicorn app.main:app --reload
```

## Features

Planned behavior, not yet implemented:

- Create, read, update, and delete projects, user stories, and tasks.
- Persistent storage in SQLite.
- Responsive dashboard shell with a sidebar, top bar, and flash area.
- One background workflow with visible job status, failure handling, and retry.

## Project structure

```text
SprintFlow/
├── requirements.txt
├── README.md
├── .gitignore
├── app/
│   ├── main.py                 # app factory, mounts, lifespan starts the worker
│   ├── config.py               # paths, database URL, app name
│   ├── database.py             # engine, session, Base, get_db
│   ├── models/
│   │   ├── project.py
│   │   ├── user_story.py
│   │   ├── task.py
│   │   └── job.py
│   ├── schemas/                # request validation for forms
│   ├── routers/
│   │   ├── dashboard.py
│   │   ├── projects.py
│   │   ├── stories.py
│   │   ├── tasks.py
│   │   └── jobs.py
│   ├── services/
│   │   └── jobs.py             # enqueue, claim, fail, retry
│   ├── workers/
│   │   └── background.py       # async poll loop, bounded retries
│   ├── templates/
│   │   ├── base.html           # SaaS shell: sidebar, top bar, flash area
│   │   ├── dashboard.html
│   │   ├── projects/
│   │   ├── stories/
│   │   ├── tasks/
│   │   └── jobs/
│   └── static/
│       ├── css/app.css
│       └── js/app.js
```

`main.py`, `config.py`, `database.py`, model modules, routers, services, workers, templates, and static assets are reserved paths. They are not part of this scaffold.

## Assignment mapping

| Requirement | Planned home |
| --- | --- |
| Project, user story, and task hierarchy | `app/models/` |
| CRUD screens | `app/routers/` and `app/templates/` |
| Database configuration | `app/config.py`, `app/database.py` |
| Persistent SQLite storage | SQLAlchemy models, runtime database file |
| Background job status, failure, and retry | `app/models/job.py`, `app/services/jobs.py`, `app/workers/background.py` |
| Responsive dashboard | `app/templates/base.html`, `app/static/css/app.css` |
