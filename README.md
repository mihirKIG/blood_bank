# Blood Management System

This is a full-stack Blood Management System built with Django + Django REST Framework. The UI uses Django templates (Bootstrap) and the backend exposes REST APIs for core functionalities.

Features implemented:
- User authentication (register, login, logout) using token authentication.
- Two roles: Admin and Donor.
- Admin can manage blood banks, donors, blood inventories, and approve/reject donation requests.
- Donor can register, update profile, request donations, and view donation history.
- Backend APIs built with Django REST Framework.
- Django templates for dashboards (Donor and Admin).
- Search/filter donors by blood group and availability.
- Basic validation and responsive templates using Bootstrap.

## Setup (Windows)

1. Create a virtual environment and activate it (using Git Bash or WSL):

```bash
python -m venv .venv
source .venv/Scripts/activate   # on Bash in Windows use source
pip install -r requirements.txt
```

2. Apply migrations and create superuser:

```bash
python manage.py migrate
python manage.py createsuperuser
```

3. Run development server:

```bash
python manage.py runserver
```

4. Open http://127.0.0.1:8000/ in your browser.

## Notes
- The default database is SQLite.
- API endpoints are available under `/api/`.
- Authentication uses DRF token authentication; obtain a token via the login endpoint.

## Next steps / Extras
- Add email notifications, hospital role, analytics charts, profile photo upload.
- Deploy to Render or Railway for live demo.
