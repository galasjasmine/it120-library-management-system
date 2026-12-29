# Library Management System (Dockerized)

**IT 120 – Integrative Programming and Technologies 2 · Final Project**
Caraga State University – College of Computing and Information Sciences

A web-based library system for managing **books**, **members**, and **borrowing/returning** of books,
packaged and deployed with **Docker** and **Docker Compose** (Flask web app + PostgreSQL database).

|                          |                                                                                       |
| ------------------------ | ------------------------------------------------------------------------------------- |
| **Group members**  | none                                                                                  |
| **Project option** | Option 2 – New system (Library Management System)                                    |
| **Design pattern** | **Repository Pattern** (with an MVC-style structure and service layer)          |
| **Stack**          | Python 3.12 · Flask 3 · SQLAlchemy 2 · PostgreSQL 16 · Gunicorn · Docker Compose |
| **Demo video**     | [youtu.be/-bbFBpaSBZ8](https://youtu.be/-bbFBpaSBZ8)                                   |

---

## Features

- **Dashboard**: counts of titles, copies on the shelf, members, active loans and overdue loans, plus recent activity.
- **Books**: add, list, search, edit and delete (ISBN must be unique; copies are tracked).
- **Members**: register, list, search, view loan history, edit and delete (each member gets a card number such as `LIB-00001`).
- **Borrowing**: lend a book to a member. The library rules are checked:
  - the book must have an available copy
  - a member can borrow at most `MAX_ACTIVE_LOANS` books (default 3)
  - a member cannot borrow two copies of the same book
  - the due date is `LOAN_DAYS` days after borrowing (default 14)
- **Returning**: mark a loan returned. A late return is fined `FINE_PER_DAY` (default ₱5.00) for each day late.
- **Health endpoint**: `GET /health` returns JSON showing that the web container can reach the database.

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS) or Docker Engine + Compose plugin (Linux)
- Git

Check the installation:

```bash
docker --version
docker compose version
```

---

## Quick start (Docker Compose)

```bash
# 1. Get the code
git clone https://github.com/galasjasmine/it120-library-management-system.git library-system
cd library-system

# 2. Create your environment file and set a password and secret key
cp .env.example .env            # Windows PowerShell: Copy-Item .env.example .env
#    then edit .env and change POSTGRES_PASSWORD and SECRET_KEY

# 3. Build the image and start both containers in the background
docker compose up --build -d

# 4. Check that both services are running (web should become "healthy")
docker compose ps
```

Open **http://localhost:8000** in your browser. Sample books, members and loans are loaded on the first start
(set `SEED_DATA=false` in `.env` to start with an empty library).

Stop the application:

```bash
docker compose down        # removes the containers; the database volume is KEPT
docker compose down -v     # removes the containers AND the database volume (full reset)
```

---

## Project structure

```
.
├── app/
│   ├── __init__.py              # Flask application factory (create_app)
│   ├── config.py                # Settings read from environment variables
│   ├── models.py                # MODEL: Book, Member, Loan tables (SQLAlchemy)
│   ├── repositories/            # REPOSITORY PATTERN
│   │   ├── base.py              #   abstract interfaces (BookRepository, ...)
│   │   ├── sqlalchemy_repository.py  #   PostgreSQL implementation (used by the app)
│   │   └── memory_repository.py #   in-memory implementation (used by unit tests)
│   ├── services/
│   │   ├── library_service.py   # Business rules (borrow, return, fines, limits)
│   │   └── __init__.py          # Composition root: wires the service to the repositories
│   ├── routes/                  # CONTROLLERS: Flask blueprints (books, members, loans, main)
│   ├── templates/               # VIEWS: Jinja2 HTML templates
│   ├── static/style.css
│   └── cli.py                   # `flask init-db` and `flask seed-db` commands
├── tests/                       # pytest unit and page tests
├── docs/                        # Documentation draft and demo script
├── Dockerfile                   # Builds the web application image
├── docker-entrypoint.sh         # Container start-up script (prepare DB, then start Gunicorn)
├── compose.yaml                 # Multi-container setup: web + db (+ optional adminer)
├── compose.dev.yaml             # Development override with a bind mount and live reload
├── .env.example                 # Template for the .env file (the real .env is never committed)
├── requirements.txt             # Python dependencies
└── wsgi.py                      # Entry point for Gunicorn and the Flask CLI
```

---

## Docker setup explained

```
 ┌──────────┐  http://localhost:8000   ┌──────────────────────────┐   db:5432    ┌──────────────────────┐
 │ Browser  │ ───────────────────────▶ │ web  (library_web)       │ ───────────▶ │ db  (library_db)     │
 └──────────┘    port mapping 8000:8000│ Flask + Gunicorn :8000   │  network     │ PostgreSQL 16 :5432  │
                                       │ image: library-web:1.0   │  "backend"   │ volume: pgdata       │
                                       └──────────────────────────┘              └──────────────────────┘
```

| Requirement           | Where / how                                                                                                                                  |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Dockerfile            | `Dockerfile`: `python:3.12-slim`, dependencies installed in a cached layer, runs as non-root `appuser`, `HEALTHCHECK` on `/health` |
| Image                 | `docker build -t library-web:1.0 .` or built by Compose (`image: library-web:1.0`)                                                       |
| Port mapping          | `ports: "${WEB_PORT:-8000}:8000"`: host port 8000 → container port 8000                                                                   |
| Environment variables | DB credentials, `SECRET_KEY` and library rules come from `.env` → `environment:` in `compose.yaml`                                  |
| Secrets               | `.env` is in `.gitignore` and `.dockerignore`; only `.env.example` (placeholders) is committed                                       |
| Volumes               | Named volume `pgdata` → `/var/lib/postgresql/data` (persistent data); bind mount `./app` in `compose.dev.yaml` (development)        |
| Networking            | Both services are on the `backend` network; the web app connects to host name `db`. The database has **no** published port.        |
| Start-up order        | `depends_on: condition: service_healthy` waits for PostgreSQL's `pg_isready` health check                                                |
| Multi-container       | `web` + `db` (required) and an optional `adminer` DB admin UI (`--profile tools`)                                                    |

---

## Useful Docker commands

### Docker Compose

```bash
docker compose up --build -d              # build and start all services
docker compose ps                         # list the services and their status
docker compose logs -f web                # follow the web app logs (Ctrl+C to exit)
docker compose logs db                    # database logs
docker compose exec db psql -U library -d library -c "SELECT title, available_copies FROM books;"
docker compose exec web flask seed-db     # run a command inside the running web container
docker compose --profile tools up -d      # also start Adminer at http://localhost:8080
docker compose down                       # stop and remove containers (data kept)
```

### Image and container lifecycle (plain Docker CLI)

```bash
docker build -t library-web:1.0 .         # build the image
docker images                             # list images
docker ps                                 # running containers
docker ps -a                              # all containers, including stopped
docker inspect library_web                # full configuration (ports, env, network, mounts)
docker inspect -f "{{json .NetworkSettings.Ports}}" library_web
docker logs library_web                   # container output
docker stop library_web                   # stop
docker start library_web                  # start again
docker restart library_web                # restart
docker rm -f library_web                  # remove (recreate with: docker compose up -d)
docker volume ls                          # list volumes
docker volume inspect library-system_pgdata
docker network inspect library-system_backend
```

### Showing that data persists

```bash
# 1. Add a book in the browser, then remove the containers:
docker compose down
# 2. Start again: the book is still there, because it is stored in the pgdata volume
docker compose up -d
```

---

## Development

**Live reload in Docker** (bind mount):

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

**Run the tests** (no Docker or PostgreSQL needed; the tests use in-memory repositories and SQLite):

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

**Run without Docker** using SQLite (useful for quick checks):

```bash
# PowerShell
$env:DATABASE_URL="sqlite:///library.db"; flask --app wsgi init-db; flask --app wsgi seed-db; flask --app wsgi run --port 8000
```

---

## Configuration reference

| Variable              | Default                                   | Used by | Meaning                                     |
| --------------------- | ----------------------------------------- | ------- | ------------------------------------------- |
| `POSTGRES_DB`       | `library`                               | db, web | Database name                               |
| `POSTGRES_USER`     | `library`                               | db, web | Database user                               |
| `POSTGRES_PASSWORD` | (required)                                | db, web | Database password                           |
| `SECRET_KEY`        | (required)                                | web     | Flask session signing key                   |
| `WEB_PORT`          | `8000`                                  | compose | Host port mapped to the web container       |
| `SEED_DATA`         | `true`                                  | web     | Load sample data when the database is empty |
| `LOAN_DAYS`         | `14`                                    | web     | Loan period in days                         |
| `MAX_ACTIVE_LOANS`  | `3`                                     | web     | Maximum books a member may borrow at once   |
| `FINE_PER_DAY`      | `5.00`                                  | web     | Fine in pesos for each day late             |
| `DATABASE_URL`      | (built from the `POSTGRES_*` variables) | web     | Overrides the full database URL             |

---

## Troubleshooting

| Problem                                     | Fix                                                                                                                         |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `Set POSTGRES_PASSWORD in your .env file` | You have not created `.env`. Run `cp .env.example .env`.                                                                |
| `port is already allocated`               | Port 8000 is in use. Set `WEB_PORT=8001` in `.env` and open http://localhost:8001.                                      |
| Web container keeps restarting              | Run `docker compose logs web`. If you changed the DB password after the first run, reset with `docker compose down -v`. |
| `failed to connect to the docker API`     | Start Docker Desktop and wait until it says "Engine running".                                                               |

---

## Documentation

- [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md): full project documentation (export it to PDF for submission)
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md): step-by-step script for the demonstration video

## Final submission package

Prepare the classroom submission with these items:

1. **GitHub repository link**: source code and this README, `.env.example`, `Dockerfile`, `docker-compose.yml`/`compose.yaml`, tests, and documentation.
2. **PDF file**: export `docs/DOCUMENTATION.md` to PDF. Section 5 contains the complete seven-item Software Design Pattern Implementation section.
3. **Screenshots**: place proof images in `docs/screenshots/` and include them in the PDF:
   image build, `docker ps`, port mapping, named volume, browser access, `/health`, logs/inspect/lifecycle, and persistence.
4. **YouTube demo link**: upload as Public or Unlisted and submit only the link; do not upload the raw `.mp4` as the deliverable.
5. **Three group members**: replace the generic Member 1/2/3 labels with the actual names and contributions before submission.
