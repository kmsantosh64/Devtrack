# DevTrack

Django REST-style API for tracking issues and the reporters who file them.
Data is stored in two JSON files, `issues.json` and `reporters.json`, instead of a database.

## How to run

```bash
# 1. (optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install Django
pip install -r requirements.txt

# 3. start the server
python manage.py runserver
```

The API is now at `http://127.0.0.1:8000/api/`.
Note: the "unapplied migrations" warning can be ignored since no database is used.

### Run the tests

```bash
python manage.py test
```

There are 35 tests for the classes and all endpoints (success and error cases).
They use temporary JSON files so the real data files are not changed.

Sample curl / Postman requests are in [REQUESTS.md](REQUESTS.md).

## Project structure

```
devtrack/
├── manage.py
├── issues.json          # issue data
├── reporters.json       # reporter data
├── devtrack/
│   ├── settings.py      # "issues" added to INSTALLED_APPS, data file paths
│   └── urls.py          # sends /api/ to issues/urls.py
└── issues/
    ├── models.py        # OOP classes: BaseEntity, Reporter, Issue, CriticalIssue, LowPriorityIssue
    ├── views.py         # the API endpoints
    ├── urls.py          # /api/reporters/ and /api/issues/
    └── tests.py         # automated tests
```

## Endpoints

### Reporters

| Method | URL | What it does | Responses |
|---|---|---|---|
| POST | `/api/reporters/` | Create a reporter. Body: `id`, `name`, `email`, `team` | 201 created, 400 if invalid (empty name, email without `@`, missing field, duplicate id) |
| GET | `/api/reporters/` | List all reporters | 200 |
| GET | `/api/reporters/?id=1` | Get one reporter | 200, 404 `{"error": "Reporter not found"}` |

### Issues

| Method | URL | What it does | Responses |
|---|---|---|---|
| POST | `/api/issues/` | Create an issue. Body: `id`, `title`, `description`, `status`, `priority`, `reporter_id` | 201 with a `message` from `describe()`, 400 if invalid |
| GET | `/api/issues/` | List all issues | 200 |
| GET | `/api/issues/?id=1` | Get one issue | 200, 404 `{"error": "Issue not found"}` |
| GET | `/api/issues/?status=open` | List issues with that status | 200 (can be an empty list), 400 for an unknown status |

Allowed `status`: `open`, `in_progress`, `resolved`, `closed`.
Allowed `priority`: `low`, `medium`, `high`, `critical`.
`created_at` is added automatically when an issue is created.

**Example: POST /api/issues/**

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1
}
```

Response `201 Created`:

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1,
  "created_at": "2026-12-03 10:44:30.874381",
  "message": "[URGENT] Login button not working on mobile — needs immediate attention"
}
```

## OOP design

- `BaseEntity` is an abstract class (ABC). Every entity has to implement `validate()`, and they all share `to_dict()`.
- `Reporter` and `Issue` inherit from `BaseEntity`.
- `CriticalIssue` and `LowPriorityIssue` inherit from `Issue` and override `describe()`.
- The POST issue view picks the class from the priority (`critical` → `CriticalIssue`, `low` → `LowPriorityIssue`, else `Issue`), calls `validate()`, saves `to_dict()`, and adds `describe()` to the response as `message`.

## Design decision

**An issue can only be created for a reporter that already exists.**
Before saving an issue, the view checks `reporters.json` for the given `reporter_id`. If it isn't there,
the API returns `400 {"error": "Reporter with id 42 does not exist"}`.

Why: one reporter can have many issues, and the issue stores `reporter_id`. With a database a foreign key
would handle this, but JSON files have nothing like that, so without the check an issue could point to a
reporter that doesn't exist.

Duplicate ids are also rejected with 400 so that `?id=` always finds exactly one record.

## Postman screenshots

### Success: POST /api/issues/ (201 Created)

![POST issue success](screenshots/post-issue-success.png)

### Failure: GET /api/issues/?id=99 (404 Not Found)

![GET issue not found](screenshots/get-issue-404.png)

### Failure: POST /api/issues/ with empty title (400 Bad Request)

![POST issue empty title](screenshots/post-issue-400.png)
