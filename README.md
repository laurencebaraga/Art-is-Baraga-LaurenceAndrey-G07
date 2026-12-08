# Art-is

Art-is is a web app where student artists can share their artworks and get critiques from other students.

## Tech Stack

- Python 3
- Django (full stack, using Django templates)
- PostgreSQL (hosted on Supabase)
- Supabase Storage (artwork image files)
- Pillow (for profile photo uploads)
- python-dotenv (for the `.env` file)
- supabase-py (server-side storage uploads)

## Setup (Windows PowerShell)

### 1. Clone the repo

```
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Create and turn on the virtual environment

Create it (first time only):

```
python -m venv .venv
```

Turn it on:

```
.venv\Scripts\activate
```

You should see `(.venv)` at the start of the terminal line.

If PowerShell says scripts are disabled, run this once and try again:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

To turn it off, type `deactivate`.

### 3. Install the packages

```
pip install -r requirements.txt
```

### 4. Create the `.env` file

Create a file named `.env` in the project root (the same folder as `manage.py`) with this inside:

```
SECRET_KEY=put-your-own-secret-key-here
DEBUG=True
```

To make a secret key:

```
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Set up the database

```
python manage.py migrate
```

### 6. Create the admin account

```
python manage.py createsuperuser
```

Use the test account below. If Django warns that the password is too similar to the username, type `y` to continue, since this is only for local testing.

### 7. Run the server

```
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser. To stop the server, press `Ctrl + C`.

## Test Account (local development only)

| Field | Value |
|---|---|
| Username | `superadmin` |
| Password | `superadmin123` |

This account only exists in the local database, so create it with the `createsuperuser` step above. Change this password before using a real database or deploying the project.

To test the Artist role, register a new account on the Register page.

## Main URLs

| URL | Page |
|---|---|
| `/accounts/register/` | Register |
| `/accounts/login/` | Login |
| `/accounts/profile/` | View profile |
| `/accounts/profile/edit/` | Edit profile |
| `/` | Redirects to the dashboard for your role |
| `/artist/` | Artist dashboard |
| `/admin-panel/` | Admin dashboard |
| `/admin/` | Django admin site |

## Project Structure

```
artis/
├── manage.py
├── requirements.txt
├── .env                  (not pushed)
├── .gitignore
├── artis/                (project settings and main urls)
├── accounts/             (custom user, forms, register, login, profile)
├── dashboard/            (role-based dashboards)
└── templates/
    ├── base.html
    ├── accounts/
    └── dashboard/
```

## Commit Style

This project uses conventional commits, for example:

- `feat(accounts): add register form`
- `fix(accounts): correct email validation`
- `chore: update requirements`

## Notes

- `.env`, `.venv/`, `db.sqlite3`, and `media/` are in `.gitignore` and should never be pushed.

## Author

Lastname, Firstname - Section

## Core Feature: Artwork Posting and Critiques

Student artists post their artworks and can ask for feedback. Other artists then leave structured critiques.

- Artists upload artworks with a title, image (JPG or PNG, up to 30 MB), optional description, and optional tags
- An artist can mark a post as "looking for feedback" with an optional question
- Only posts marked "looking for feedback" can receive critiques
- Artists can edit or delete their own artworks, and deleting an artwork also deletes its critiques
- Artists can critique other artists' posts (not their own), once per post, and can edit or delete their own critique
- The artist dashboard shows a feed of recent artwork, with feedback requests highlighted
- Artists and admins can like any artwork once (clicking again removes the like) and leave comments
- Users can edit or delete only their own comments, and deleting an artwork also deletes its likes and comments
- Artists can follow other artists (once each, and never themselves), and the dashboard has a Following tab with only their posts

## Database Setup (PostgreSQL / Supabase)

Add these to your `.env` file (from the Supabase Connect button, Session pooler):

```
DB_NAME=postgres
DB_USER=postgres.your-project-ref
DB_PASSWORD=your-db-password
DB_HOST=aws-0-your-region.pooler.supabase.com
DB_PORT=5432
```

Then run `python manage.py migrate` and `python manage.py createsuperuser`.

## Artwork File Storage (Supabase Storage)

The PostgreSQL database stores artwork records and image paths; the image files themselves are stored in Supabase Storage.

1. In the Supabase dashboard, create a **public** Storage bucket named `artworks`.
   Set its maximum file size to at least 30 MB.
2. Add these values to the root `.env` file:

```
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-server-only-service-role-key
SUPABASE_STORAGE_BUCKET=artworks
```

Keep the service-role key private. Never put it in frontend code or commit it to source control. Public bucket images can be viewed by anyone with their URL.

After setting up the bucket and credentials, run:

```
python manage.py migrate
python manage.py migrate_artwork_media
```

The second command copies existing artwork files from local `media/` into the bucket and updates their database paths. It is safe to rerun; already-uploaded files are skipped.

## Branching

- `main`: stable code only
- `develop`: integration branch
- `feature/<name>`: one branch per feature, merged into `develop` with a pull request

## Running the Tests

Turn on the virtual environment, then run:

```
python manage.py test
```

The tests are in `gallery/tests.py`. They cover uploading artworks, validation errors, login and role checks, blocked access to other users' records, and the critique rules (one per post, not on your own post, only on posts looking for feedback).