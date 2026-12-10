# LookerAI — Backend (Phase 1: Foundation)

Modular monolith: Django + DRF + PostgreSQL. Phase 1 = project structure, tenants, API-key auth, Docker.

## Local setup (Windows PowerShell)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements/dev.txt
docker compose up -d db redis
copy .env.example .env      # then set env vars or use defaults
python manage.py makemigrations tenants
python manage.py migrate
python manage.py createsuperuser
python manage.py create_tenant "Test Marketplace" --active
python manage.py runserver
```
## Try it
```
curl -H "Authorization: Bearer lk_xxxxxxxx_..." http://localhost:8000/v1/partners/me
```
## Tests
```
pytest
```
