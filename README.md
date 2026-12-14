# Rebblet

Rebblet is a Django social media application for publishing posts, interacting through comments and replies, liking posts, uploading media, searching content, and resetting passwords with OTP verification.

It includes server-rendered pages, a Django REST Framework post API, Cloudinary media storage, Celery email tasks, object-level permissions, and support for both SQLite and PostgreSQL.

## Features

- User registration, login, and logout
- Password reset through a six-digit email OTP
- Create, edit, and delete posts
- Add, view, and delete comments
- Add, view, and delete comment replies
- Like or unlike posts
- Upload images and videos through Cloudinary
- Search posts by title or content
- Paginated REST API for posts
- Django admin with Guardian object permissions and Unfold styling
- Celery-backed email delivery

## Tech Stack

- Python 3.12
- Django 5
- Django REST Framework
- Celery and Redis
- Cloudinary
- PostgreSQL or SQLite
- django-guardian
- django-unfold
- WhiteNoise
- Gunicorn

## Architecture

```mermaid
flowchart LR
    Browser["Browser"] --> Django["Django views and templates"]
    Browser --> API["Django REST Framework"]

    Django --> Auth["Django authentication"]
    Django --> ORM["Django ORM"]
    API --> ORM

    ORM --> SQLite["SQLite for development"]
    ORM --> Postgres["PostgreSQL for production"]

    Django --> Cloudinary["Cloudinary media upload"]
    Django --> Celery["Celery task queue"]
    Celery --> Redis["Redis broker"]
    Celery --> SMTP["SMTP email delivery"]
```

### Core models

| Model | Purpose |
|---|---|
| `NewsModel` | Posts with an author, title, content, and creation time |
| `Comments` | Comments associated with posts |
| `Reply` | Replies associated with comments |
| `Likes` | One user-like record for a post |
| `MediaModel` | Optional image or video metadata for a post |
| `OTPcode` | Password-reset OTP codes |

## Project Structure

```text
social-media-app/
├── manage.py
├── Procfile                  # Gunicorn and Celery startup
├── requirements.txt          # Python dependencies
├── runtime.txt               # Python runtime
├── Rebblet/
│   ├── settings.py           # Environment, database, storage, email, Celery
│   ├── urls.py               # Root URL configuration
│   ├── celery.py             # Celery application
│   ├── wsgi.py
│   └── asgi.py
├── rebbletapp/
│   ├── models.py             # Database models
│   ├── views.py              # Web and API views
│   ├── urls.py               # Application routes
│   ├── forms.py              # Media and post-edit forms
│   ├── serializers.py        # DRF post serializer
│   ├── tasks.py              # Celery email task
│   ├── templates/            # HTML templates
│   ├── static/               # Source CSS and JavaScript
│   └── migrations/
└── staticfiles/              # Collected static assets
```

## Requirements

- Python 3.12
- Redis for Celery
- SMTP email credentials for password-reset emails
- Cloudinary credentials for media uploads
- PostgreSQL only when using production database mode

## Local Setup

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/zarniminnnyan/social-media-app.git
cd social-media-app

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Create a `.env` file

```dotenv
PROJECT_NAME=Rebblet
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DEBUG_METHOD=True
PRODUCTION=False

CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret

EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-password

CELERY_BROKER_URL=redis://127.0.0.1:6379/0
```

`PROJECT_NAME` must remain `Rebblet`, matching the Django project package used by `manage.py`, ASGI, WSGI, and Celery.

### 3. Apply database migrations

```bash
python manage.py migrate
python manage.py createsuperuser
```

Development uses SQLite at `db.sqlite3` unless `PRODUCTION=True`.

### 4. Start Redis and Celery

Start Redis using the command appropriate for your operating system, then run:

```bash
celery -A Rebblet.celery worker --pool=solo --loglevel=INFO
```

### 5. Start Django

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

The Django admin is available at `http://127.0.0.1:8000/admin/`.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `PROJECT_NAME` | Yes | Django project package name; set to `Rebblet` |
| `DJANGO_SECRET_KEY` | Yes | Django signing secret |
| `DEBUG_METHOD` | No | Set to `True` for development |
| `PRODUCTION` | No | Set to `True` to use PostgreSQL and Cloudinary storage |
| `DATABASE_URL` | Production only | PostgreSQL connection URL |
| `CLOUDINARY_CLOUD_NAME` | Media uploads | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Media uploads | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Media uploads | Cloudinary API secret |
| `EMAIL_HOST` | OTP emails | SMTP server hostname |
| `EMAIL_HOST_USER` | OTP emails | SMTP account username |
| `EMAIL_HOST_PASSWORD` | OTP emails | SMTP account password |
| `CELERY_BROKER_URL` | Celery | Redis or compatible Celery broker URL |

## Main Routes

| Route | Purpose |
|---|---|
| `/user/` | Registration |
| `/user-login/` | Login |
| `/article/` | Post feed |
| `/post-articles/` | Create a post |
| `/editpost/<id>/` | Edit a post |
| `/delete/<id>/` | Delete a post |
| `/comment/<post_id>/` | Add a comment |
| `/reply/<comment_id>/` | Add a reply |
| `/media/<post_id>/` | Upload media |
| `/search/?q=<query>` | Search posts |
| `/likepost/` | Toggle a post like |
| `/results/<id>/` | View post details |
| `/resetpassword/` | Request a password reset |
| `/verify/<user_id>/` | Verify the OTP |
| `/articles/api/` | Paginated DRF post API |

The post API is protected by `IsAuthenticated`. It returns title, content, author name, and creation time in pages of five records.

Example request:

```bash
curl \
  -u "username:password" \
  http://127.0.0.1:8000/articles/api/
```

## Media and Password Reset

### Media uploads

Media uploads use Cloudinary and accept:

- Images up to 20 MB
- Videos up to 50 MB
- One media file per post

The supported image and video formats are validated by the model and upload view.

### Password reset

1. Enter a username on the reset-password page.
2. Django creates a random six-digit OTP.
3. Celery sends the OTP through SMTP.
4. The OTP is checked against the latest record for the user.
5. A valid OTP updates the user password.

Celery retries failed email tasks up to three times with a 60-second delay.

## Production

Set `PRODUCTION=True` and provide `DATABASE_URL`, Cloudinary, SMTP, Celery, and Django environment variables.

The `Procfile` runs the Celery worker and then:

1. Applies database migrations
2. Starts Gunicorn on `$PORT`

```text
celery -A Rebblet.celery worker --pool=solo --loglevel=INFO
python manage.py migrate
gunicorn Rebblet.wsgi --bind 0.0.0.0:$PORT
```

In production, Django uses PostgreSQL, Cloudinary storage, and WhiteNoise static-file handling.

For deployment behind a custom domain, update `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` in `Rebblet/settings.py`.

## Static and Test Commands

Collect static files:

```bash
python manage.py collectstatic --noinput
```

Run Django tests:

```bash
python manage.py test
```

Check for project configuration issues:

```bash
python manage.py check
```
