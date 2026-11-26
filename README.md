# TaskFlow — Collaborative Project Management & Kanban Platform

TaskFlow is a full-stack collaborative project management web application built with **Python, Django, SQLite, HTML5, CSS3, and Vanilla JavaScript**. Designed for agile team sprints, it features multi-member workspaces, Kanban boards (`To Do`, `In Progress`, `Done`), inline task editing, threaded comments, an activity audit trail, and live polling notifications.

## Key Features
- **Authentication & Role-Based Workspace Access:** Secure user registration, login/logout, and project-level member permissions.
- **Group Projects & Sprint Progress Tracking:** Create shared team workspaces, invite collaborators, and track real-time completion percentages.
- **Interactive Kanban Board:** Create tasks with priority tags (`Low`, `Medium`, `High`), due dates, and assignees; transition cards across workflow stages or edit details inline.
- **Threaded Discussions & Activity Audit Trail:** Collaborators can comment directly on task cards while every workspace action is logged chronologically.
- **Live Sync & Notifications:** Background polling endpoint (`/api/project/<id>/live/`) updates unread alerts, sprint progress, and board state automatically.
- **Automated Test Suite:** Unit and integration tests covering access controls, task lifecycle, comments, and live sync APIs.

## Tech Stack
- **Backend:** Python 3, Django 6
- **Database:** SQLite (Django ORM)
- **Frontend:** Django Templates, Custom CSS (Plum, Mauve & Blush Theme), Vanilla JS (Fetch API)

## Local Setup & Running Tests
```bash
# 1. Clone the repository
git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
cd <your-repo-name>

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies & apply migrations
pip install django
python manage.py migrate

# 4. Run automated tests
python manage.py test

# 5. Start development server
python manage.py runserver