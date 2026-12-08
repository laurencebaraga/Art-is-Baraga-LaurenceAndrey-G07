# Art-is

Art-is is a Django web app where student artists share artwork, follow one another, and exchange feedback.

## Features

- Upload JPG and PNG artwork with titles, descriptions, tags, and optional feedback questions.
- Request structured critiques on artwork; each artist can critique a post once.
- Like and comment on posts, and follow other artists.
- Edit or delete your own artwork, critiques, and comments.
- Use role-based artist and administrator dashboards.
- Store artwork and profile images in Supabase Storage.

## Technology

- Python and Django templates
- PostgreSQL on Supabase
- Supabase Storage
- Pillow for image handling

## Setup (Windows PowerShell)

### 1. Clone the repository and create a virtual environment

```powershell
git clone <repository-url>
cd <repository-folder>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow local scripts for your user and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure Supabase

Create a Supabase project, then collect:

- **PostgreSQL connection details:** Supabase **Connect > Session pooler**.
- **Project URL:** Supabase **Connect** or **Project Settings > API**.
- **Service-role key:** **Project Settings > API Keys > Legacy API keys**. Keep this server-side key private.

Create a **public** Storage bucket named `artworks` and set its maximum upload size to at least 30 MB. Artwork and profile images share this bucket. Because it is public, anyone with an image URL can view those files.

### 4. Create the root `.env` file

Create `.env` in the same folder as `manage.py` and add your values:

```dotenv
SECRET_KEY=replace-with-a-generated-secret
DEBUG=False
SECURE_SSL_REDIRECT=False
SERVE_LOCAL_MEDIA=False

DB_NAME=postgres
DB_USER=postgres.your-project-ref
DB_PASSWORD=your-database-password
DB_HOST=your-session-pooler-host
DB_PORT=5432

SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_STORAGE_BUCKET=artworks
```

Replace every example value with the value for your project. For `SUPABASE_URL`, use the base project URL (for example, `https://abc123.supabase.co`), not a database URL or a URL ending in `/rest/v1`.

Generate a Django secret with:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

The `.env` file is gitignored. Never commit it or expose the service-role key in frontend code.

### 5. Apply migrations and create an administrator

```powershell
python manage.py migrate
python manage.py createsuperuser
```

Artists can register through the app's **Register** page.

### 6. Start the development server

With `DEBUG=False`, use Django's insecure static-file serving only for local development:

```powershell
python manage.py runserver --insecure
```

Open `http://127.0.0.1:8000/`. Stop the server with `Ctrl+C`. If you set `DEBUG=True` for local debugging, use `python manage.py runserver` instead; debug mode is not suitable for production.

Set `SECURE_SSL_REDIRECT=True` in the production environment only when the host provides HTTPS and forwards `X-Forwarded-Proto: https`. Leave it `False` for the local development server.

## Existing local images

If artwork or profile images are still in the local `media/` folder, migrate them after configuring the bucket and credentials:

```powershell
python manage.py migrate_artwork_media
```

The command uploads existing artwork and profile images to `artworks` and updates their database paths. It skips files already present in the bucket. Keep the local copies until you have confirmed the migrated images load correctly.

## Upload limits

- Artwork image: JPG or PNG, up to 30 MB.
- Profile photo: JPG or PNG, up to 5 MB.

The Supabase bucket's upload limit must be at least as large as the artwork limit.

## Main URLs

| URL | Page |
|---|---|
| `/` | Redirect to the signed-in user's dashboard |
| `/artist/` | Artist dashboard |
| `/admin-panel/` | Administrator dashboard |
| `/gallery/` | Artwork gallery |
| `/gallery/mine/` | Your artworks |
| `/accounts/register/` | Register |
| `/accounts/login/` | Log in |
| `/accounts/profile/` | Your profile |
| `/accounts/profile/edit/` | Edit your profile |
| `/admin/` | Django admin |

## Migrations

When Django models change, generate and apply migrations:

```powershell
python manage.py makemigrations
python manage.py migrate
```

To check whether model changes need a migration:

```powershell
python manage.py makemigrations --check --dry-run
```

## Tests

Run the test suite with:

```powershell
python manage.py test
```

Django creates a temporary database named `test_<DB_NAME>` and drops it afterward. Use a disposable development/test database, not production. If cleanup reports that the test database is still in use, close any other process or database client connected to it.

## Project structure

```text
accounts/     Authentication, profiles, and following
artis/        Django settings and project URLs
dashboard/    Role-based dashboards
gallery/      Artwork, critiques, comments, likes, and storage
static/       CSS and other static assets
templates/    Django templates
manage.py     Django command-line entry point
```

## Deployment
**Live site:** https://YOUR-SERVICE.onrender.com
(Free hosting sleeps when idle. The first load may take about a minute.)

### Test accounts (test passwords only)
| Role | Username | Password |
|---|---|---|
| Admin | testadmin | ArtisDemo2026! |
| Artist | testartist | ArtisDemo2026! |

### Deployment steps followed
1. Created a Supabase project, a public Storage bucket `artworks`, and copied the Session pooler connection details.
2. Added production settings: env-based `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, WhiteNoise for static files, HTTPS and secure cookies.
3. Added `requirements.txt` and `build.sh` (install, collectstatic, migrate).
4. Created a Render Web Service from the `main` branch: build `bash build.sh`, start `gunicorn artis.wsgi:application --workers 2 --timeout 120`.
5. Set environment variables on Render (no secrets in the code).
6. Ran `python manage.py seed_demo` to create test accounts and sample data.
7. Verified the site over HTTPS in an incognito window.

## Development workflow

- `main`: stable code
- `develop`: integration branch
- `feature/<name>`: feature branches, merged into `develop` through a pull request

Use conventional commit messages, such as `feat(accounts): add registration form` or `fix(gallery): correct artwork upload validation`.