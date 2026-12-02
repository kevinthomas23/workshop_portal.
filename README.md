# Departmental Workshop & Speaker Portal (Django)

HTML + CSS + Django project `workshop_portal` with two apps: `accounts` (signup/login/logout, profile photo) and `workshops` (CRUD, pagination, proposals).

## 1. Run locally in VS Code
```bash
# open the folder in VS Code (File > Open Folder), then open the terminal (Ctrl + `)
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env
python manage.py migrate
python manage.py createsuperuser # this user is the "coordinator" (is_staff)
python manage.py seed_workshops  # optional: 12 sample workshops to demo pagination
python manage.py runserver
```
Open http://127.0.0.1:8000/ . In VS Code choose the `venv` interpreter (Ctrl+Shift+P > "Python: Select Interpreter"). Press F5 to run with the debugger.

Run tests: `python manage.py test`

## 2. Feature map (rubric)
| Rubric item | Where |
|---|---|
| HTML/CSS + validation | `static/css/style.css`, `static/js/validation.js` (client side), `workshops/forms.py`, `workshops/models.py`, `accounts/validators.py` (server side) |
| Templates | `templates/base.html` (blocks, CSRF, messages, badges), `templates/workshops/*`, `templates/accounts/*` |
| CRUD via ORM | `workshops/views.py` (create/detail/update/delete/approve) |
| Auth + profile image | `accounts/` (signup, login, logout, profile; JPG/PNG/WEBP, max 2 MB, old file deleted on replace) |
| Pagination | `workshop_list` in `workshops/views.py`, 5 per page, Previous/Next/page numbers, invalid page handling |
| Git + hosting | sections 3 and 4 below |

Roles: any logged-in user can **propose** a workshop (status *Pending*). Staff/coordinators publish directly or click **Approve**. Owners and staff can edit/delete.

## 2b. Roles and workflow
| Who | What they can do |
|---|---|
| Visitor | Browse approved workshops (paginated), see seats left |
| Student (any registered user) | Register / cancel for approved upcoming workshops, see **My Registrations**, propose workshops (they appear under **My Proposals** as *Pending approval*) |
| Coordinator (staff user, e.g. the superuser) | **Approval Queue** page: Approve or Reject proposals; create workshops that publish immediately; edit/delete any workshop; see the list of registered students on each workshop page |

Proposal lifecycle: Student proposes -> *Pending* (visible only to the proposer and coordinators) -> coordinator **Approves** -> *Approved*: appears in the public catalogue and opens for registration. If **Rejected**, the proposer edits it and it returns to *Pending*.
To make a normal user a coordinator: Django admin (`/admin/`) > Users > tick **Staff status**.

## 3. Git: incremental commits
```bash
git init
git add .gitignore requirements.txt manage.py workshop_portal
git commit -m "Initialize Django project workshop_portal with settings"
git add accounts
git commit -m "Add accounts app: profile model, signup/login/logout, image validation"
git add workshops/models.py workshops/forms.py workshops/migrations workshops/apps.py workshops/__init__.py
git commit -m "Add Workshop model and validated form"
git add workshops/views.py workshops/urls.py workshops/admin.py
git commit -m "Add workshop CRUD views, approval flow and pagination"
git add templates static
git commit -m "Add base template, pages, responsive CSS and client-side validation"
git add workshops/tests.py workshops/management
git commit -m "Add tests and seed_workshops command"
git add .
git commit -m "Add deployment files (Procfile, build.sh) and README"
git branch -M main
git remote add origin https://github.com/<your-username>/workshop_portal.git
git push -u origin main
```

## 4. Deploy
### Option A: PythonAnywhere (easiest, media files persist)
1. Create a free account, open a **Bash console**, then:
   `git clone https://github.com/<you>/workshop_portal.git && cd workshop_portal`
   `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt`
2. Create `.env` with `DJANGO_SECRET_KEY=<random>`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=<you>.pythonanywhere.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://<you>.pythonanywhere.com`
3. `python manage.py migrate && python manage.py createsuperuser && python manage.py collectstatic --no-input`
4. Web tab > Add new web app > Manual configuration. Set the virtualenv path, edit the WSGI file to:
   ```python
   import os, sys
   sys.path.insert(0, "/home/<you>/workshop_portal")
   os.environ["DJANGO_SETTINGS_MODULE"] = "workshop_portal.settings"
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
5. Static files mapping: `/static/` -> `/home/<you>/workshop_portal/staticfiles`. Reload. (WhiteNoise also serves static; media is served by the Django route.)

### Option B: Render
1. New > Web Service > connect the GitHub repo. Build command: `./build.sh`. Start command: `gunicorn workshop_portal.wsgi`.
2. Environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_SUPERUSER_USERNAME/EMAIL/PASSWORD`, and `DATABASE_URL` (create a free Render PostgreSQL and paste its internal URL).
3. Note: Render's free disk is ephemeral, so uploaded profile photos vanish on redeploy. Attach a Render Disk mounted at `<project>/media`, or use PythonAnywhere for the exam demo.

Never commit `.env`; secrets live only in environment variables.
