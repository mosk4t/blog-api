# Blog API — Homeworks 1 + 2

Django REST API with JWT login, a custom email-based user model, a repeatable
Faker seed command and an Unfold-powered administration dashboard.

## ERD

![Entity Relationship Diagram](docs/erd.svg)

`User` has many `Post` and `Comment`; `Category` has optional one-to-many with
`Post`; `Post` has many `Comment` and many-to-many with `Tag`.

## Getting started

Requires **Python 3.12+**. Work in the repository root.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements/dev.txt
# Windows PowerShell: Copy-Item settings/.env.example settings/.env
# macOS/Linux: cp settings/.env.example settings/.env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Open **http://127.0.0.1:8000/admin/** and log in with the superuser you created.
Local settings are SQLite (`BLOG_ENV_ID=local`). Production settings use PostgreSQL
(`BLOG_ENV_ID=prod`). Edit `settings/.env` and replace all sample secrets before
deployment. The `.env` file is ignored by Git; only `.env.example` is committed.

## Seed command (Homework 2 Part 1)

The seed command generates users, categories, tags, posts and comments, with
unique emails/slugs, hashed passwords, and approximately 70% published posts.

```bash
python manage.py seed
python manage.py seed --users 50 --posts 300 --comments 1500
python manage.py seed --clear
python manage.py seed --users 0 --posts 0 --comments 0
python manage.py seed --help
```

| Argument | Default | Explanation |
|---|---:|---|
| `--users` | 20 | Number of new users |
| `--posts` | 100 | Number of new posts |
| `--comments` | 500 | Number of new comments |
| `--clear` | off | Delete existing content and non-superuser accounts |

**Demo user password:** `DemoPassword2026!`. It is for local test data **only**.
Each new user receives the same hash from a single call to `make_password`.
Users, posts and comments use `bulk_create`; the many-to-many tag association
is applied after post IDs become available. Repeat runs preserve existing data;
`--clear` preserves superusers. Negative counts and impossible combinations raise
`CommandError`.

## Admin interface (Homework 2 Part 2)

The Unfold theme includes:

- Custom teal accent, blog branding, environment badge, site dropdown and
  grouped sidebar, with user/access pages hidden from non-superusers.
- Search with **Ctrl+K** or **Cmd+K** over configured admin models, with a
  draft-count badge on Posts and All / Published / Drafts changelist tabs.
- Searchable Category and Tag tables with computed post counts; expandable
  category rows and automatic slugs.
- Comment date-range and autocomplete filters and efficient foreign-key loading.
- Users with header/initials, colored active/staff badges, tabbed edit form,
  password change, and bulk Activate / Deactivate actions.
- Posts with filters, colored status, tag dropdown, sortable comment counts,
  expandable comment rows, autocomplete fields, WYSIWYG editor, tabs,
  paginated comment inline, and publish/unpublish actions.
- Dashboard with four KPI cards, posts-by-category bar chart, top five authors
  table, and published/draft progress bars.

Before submission, **capture four actual screenshots** using instructions in
[docs/screenshots/README.md](docs/screenshots/README.md). They are not included as
pretend images because they need the running Django application.

**GitHub repository link:** set `BLOG_GITHUB_URL` in `settings/.env` to your real
public `blog-api` repository before showing the admin.

## REST API (Homework 1)

| Method | URL | Description |
|---|---|---|
| POST | `/api/auth/register/` | Create account |
| POST | `/api/auth/token/` | JWT login with email/password |
| POST | `/api/auth/token/refresh/` | Refresh access token |
| GET | `/api/auth/me/` | Current user profile |
| GET/POST | `/api/posts/` | List published/own posts; create |
| GET/PATCH/DELETE | `/api/posts/{slug}/` | Read/change/delete posts |
| GET/POST | `/api/comments/` | List/create comments |
| GET/POST | `/api/categories/` and `/api/tags/` | List; staff-only changes |

Example JWT login:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"your-password"}'
```

Use `Authorization: Bearer <access-token>` for protected routes.

## Quality gates

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python -m ruff check .
```

The initial migrations for `auths.User` and all blog models are committed.
No new schema migration is needed for Homework 2.

## Required Git workflow

Create the **public GitHub repository** `blog-api` yourself (your GitHub
credentials are not available to this project). Keep both homework branches:

1. Implement HW1 on `hw1`; merge it into `main` but don't delete the branch.
2. Implement HW2 on `hw2` created from `main`; merge it into `main` but don't
   delete `hw2`.

A ready-made local Git history is available in the separately provided Git
bundle, in addition to zip archives for each homework.


## Homework 3 - Django ORM 

Homework 3 extends the existing Blog API ptoject with realistic seed dates and 50 Django ORM queries.

### Part 1 - Realistic Dates 

The seed command now generates:

- Post creation dates within the last 365 days.
- Approximately 30% of posts with modified dates.
- Comment dates between post creation and current time.

Dates are updated using bulk_update().

### Part 2 - Queries command 

Run all read queries:

'''bash
py manage.py queries
'''

Run a specific query:

'''bash
py manage.py queries --number 31
'''

Show generated SQL:

'''bash
py manage.py queries --number 6 --sql
'''

### Part 3 - 50 ORM queries

The queries are defined in apps/blog/queries.py

The management command is defined in apps/blog/management/commands/queries.py

## Homework 4 — REST API, Redis, Celery

### API

URLs have no / at the end. Send the token in Authorization: Bearer <access token>.

| Method | URL | Who | What |
|—|—|—|—|
| POST | /api/auths/v1/users/register | everyone | Create a user |
| POST | /api/auths/v1/users/login | everyone | User in body, tokens in X-Access-Token / X-Refresh-Token |
| POST | /api/auths/v1/token/refresh | everyone | {“refresh”: “...”} → new token in X-Access-Token |
| GET, PATCH | /api/auths/v1/users/me | logged in | Own profile, PATCH changes the names |
| GET | /api/blog/v1/categories | everyone | Categories A → Z (cached 10 min) |
| GET | /api/blog/v1/tags | everyone | Tags A → Z (cached 10 min) |
| GET | /api/blog/v1/posts | everyone | Published posts, 10 per page, ?page=2, ?category=<slug> |
| POST | /api/blog/v1/posts | logged in | Create a post |
| GET | /api/blog/v1/posts/<id> | everyone | One post, a draft only for its author |
| PATCH | /api/blog/v1/posts/<id> | author | Change a post |
| DELETE | /api/blog/v1/posts/<id> | author or staff | Delete a post |
| GET, POST | /api/blog/v1/posts/<id>/comments | everyone / logged in | Comments of a published post |

How to get a token:

1. POST /api/auths/v1/users/login with {“email”: “...”, “password”: “...”}.
   Seed users have the password DemoPassword2026!.
2. Take the access token from the response header X-Access-Token (Postman: Headers tab).
3. Send it as Authorization: Bearer <access token>. It lives 15 minutes.
   Get a new one from token/refresh with the refresh token (lives 1 day).

Postman collection: docs/blog-api.postman_collection.json.

### Redis and Celery
docker run -d —name blog-redis -p 6379:6379 redis:7
docker exec -it blog-redis redis-cli ping   # PONG

Add BLOG_REDIS_URL=redis://localhost:6379/0 to settings/.env, then:
python manage.py migrate
python manage.py seed
python manage.py runserver
celery -A settings worker —loglevel=info   # second terminal, add —pool=solo on Windows

New-comment emails are printed in the worker terminal (console email backend).