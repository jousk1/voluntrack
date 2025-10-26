# VolunTrack (Django)

A minimal volunteer management app with two roles (volunteers & coordinators), event signups, contribution logs requiring coordinator approval, and basic reports with charts.

## Quickstart

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
. .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser

# Optional: create sample departments and a coordinator user
python manage.py bootstrap

python manage.py runserver
```
- Login pages live at `/accounts/login/`.
- Admin at `/admin/`.
