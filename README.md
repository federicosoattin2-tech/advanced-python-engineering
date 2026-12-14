# Advanced Python Engineering

A compact portfolio project: a task-management REST API built with Python, FastAPI, Pydantic, and SQLite.

## Features
- REST endpoints to create, list, retrieve, complete, and delete tasks.
- Input validation and typed response models.
- SQLite persistence with parameterized SQL.
- Application factory for isolated test environments.
- Interactive OpenAPI documentation.

## Requirements
- Python 3.10+
- FastAPI
- Uvicorn

## Install
```bash
python -m pip install fastapi uvicorn
```

## Run
```bash
uvicorn advanced_python_engineering:app --reload
```
Open `http://127.0.0.1:8000/docs`.

## Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/tasks` | Create a task |
| GET | `/tasks` | List tasks; optional `?status=open` |
| GET | `/tasks/{task_id}` | Retrieve a task |
| POST | `/tasks/{task_id}/complete` | Complete a task |
| DELETE | `/tasks/{task_id}` | Delete a task |

## Example request
```json
{
  "title": "Build an API",
  "description": "Create and test a REST endpoint"
}
```

## Design notes
The API layer is separated from the SQLite repository. SQL statements use bound parameters, request data is validated with Pydantic, and `create_app()` supports dependency injection for test isolation.

This is a portfolio demonstration project, not a production-hardened service.
