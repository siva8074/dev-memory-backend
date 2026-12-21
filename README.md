# DevMemory Backend

Django REST API for DevMemory: developer knowledge, issue-resolution history, and engineering analytics.

Frontend: [dev-memory-frontend](https://github.com/YOUR_USERNAME/dev-memory-frontend)

## Structure

```
apps/        accounts, organizations, projects, issues, analytics
config/      settings, urls, wsgi
manage.py
requirements.txt
Dockerfile
docker-compose.yml   Postgres + API
```

## Run with Docker

1. `cp .env.example .env`
2. `docker compose up --build`
3. API: http://localhost:8000/api/v1/
4. Swagger: http://localhost:8000/api/schema/swagger-ui/

Create an admin user:

```
docker compose exec backend python manage.py createsuperuser
```

## Run without Docker

Requires a running PostgreSQL and the variables from `.env.example`.

```
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
