# Library Management System
## Containerization and Deployment of a Web-Based System Using Docker

**IT 120 – Integrative Programming and Technologies 2 · Final Project · 1st Semester, 2026-2027**
Caraga State University – College of Computing and Information Sciences

| | |
|---|---|
| Group members | Member 1 · Member 2 · Member 3 |
| Instructor | Instructor name — replace before submission |
| GitHub repository | https://github.com/galasjasmine/it120-library-management-system |
| Demonstration video | Replace with the Public/Unlisted YouTube URL |
| Date submitted | December 30, 2026 |

> **To finish this document:** fill in the placeholders above, add your screenshots where it says
> `[Screenshot: …]`, then export to PDF (VS Code "Markdown PDF" extension, or open on GitHub → Print → Save as PDF).
> The diagrams are written in Mermaid; GitHub draws them automatically. To get images for the PDF,
> paste each diagram into https://mermaid.live and export it as PNG.

---

## 1. System Overview

The **Library Management System** is a web application that a school library uses to keep track of
its book collection, its registered members, and which books are currently borrowed.

**Main features**

| Module | Features |
|---|---|
| Dashboard | Totals for titles, copies on the shelf, members, books on loan and overdue loans; list of overdue books; recent activity |
| Books | Add, list, search (title, author, ISBN, category), edit and delete books; track total and available copies |
| Members | Register, list, search, edit and delete members; each member gets a library card number (`LIB-00001`); view a member's loan history |
| Loans | Borrow a book, return a book, filter loans (active, overdue, returned, all) |
| Health check | `GET /health` returns JSON confirming the web container can reach the database |

**Library rules enforced by the system**

1. A book can be borrowed only if a copy is available.
2. A member may hold at most **3** books at a time (`MAX_ACTIVE_LOANS`).
3. A member cannot borrow two copies of the same book at once.
4. The loan period is **14 days** (`LOAN_DAYS`).
5. A late return is fined **₱5.00 per day** (`FINE_PER_DAY`).
6. A book or member with books still on loan cannot be deleted.
7. ISBNs and member email addresses must be unique.

The rules are configured through environment variables, so each deployment can change them without code changes.

---

## 2. Technologies Used

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python 3.12 | Application code |
| Web framework | Flask 3 | Routing, request handling, Jinja2 templates |
| ORM | SQLAlchemy 2 / Flask-SQLAlchemy | Mapping Python classes to database tables |
| Database | PostgreSQL 16 (Alpine image) | Persistent data storage |
| DB driver | psycopg 3 | Python ↔ PostgreSQL connection |
| Web server | Gunicorn | Production WSGI server inside the container |
| Front end | HTML5, CSS3 (Jinja2 templates) | User interface; no external CDN needed |
| Containerization | Docker Engine 29, Docker Compose v2 | Packaging, running and orchestrating the containers |
| Testing | pytest | Unit tests (business rules) and page tests |
| Version control | Git and GitHub | Source code hosting |

---

## 3. Containerization Concepts

### 3.1 Containers vs. virtual machines

| | Virtual machine | Docker container |
|---|---|---|
| What is virtualized | Hardware: each VM runs a full guest operating system | The operating system: containers share the host's kernel |
| Size | Gigabytes | Megabytes (our web image is ~244 MB, the PostgreSQL image ~420 MB) |
| Start-up time | Minutes | Seconds |
| Isolation | Strong (separate kernel) | Process-level (namespaces and cgroups) |
| Typical use | Running different operating systems, strong isolation | Packaging an application with exactly the dependencies it needs |

```
     Virtual machines                         Containers
 ┌───────┐ ┌───────┐ ┌───────┐         ┌───────┐ ┌───────┐ ┌───────┐
 │ App A │ │ App B │ │ App C │         │ App A │ │ App B │ │ App C │
 │ Libs  │ │ Libs  │ │ Libs  │         │ Libs  │ │ Libs  │ │ Libs  │
 │Guest OS│ │Guest OS│ │Guest OS│      └───────┘ └───────┘ └───────┘
 └───────┘ └───────┘ └───────┘         ┌─────────────────────────────┐
 ┌─────────────────────────────┐       │        Docker Engine        │
 │         Hypervisor          │       ├─────────────────────────────┤
 ├─────────────────────────────┤       │   Host operating system     │
 │   Host OS / hardware        │       ├─────────────────────────────┤
 └─────────────────────────────┘       │        Hardware             │
                                       └─────────────────────────────┘
```

### 3.2 Docker architecture

| Component | Role in this project |
|---|---|
| **Docker client** (`docker` CLI) | Where we type commands such as `docker compose up` and `docker ps`. It sends them to the daemon through the Docker API. |
| **Docker daemon** (`dockerd`) | Background service that builds images and creates, runs and stops containers, networks and volumes. |
| **Docker Engine** | The client, the daemon and the API together. On Windows it runs inside Docker Desktop's Linux VM (WSL 2). |
| **Image** | Read-only template. We build `library-web:1.0` from our Dockerfile and pull `postgres:16-alpine` and `adminer:4`. |
| **Container** | A running instance of an image: `library_web` and `library_db`. |
| **Registry** | Where images are stored and shared. The base images `python:3.12-slim` and `postgres:16-alpine` come from **Docker Hub**. |
| **Volume** | Persistent storage managed by Docker: `library-system_pgdata` holds the database files. |
| **Network** | `library-system_backend` lets the containers reach each other by service name (`db`). |

```mermaid
flowchart LR
    CLI["Docker client<br/>(docker / docker compose)"] -- "REST API" --> D["Docker daemon"]
    subgraph Host["Docker host"]
      D --> I1["Image: library-web:1.0"]
      D --> I2["Image: postgres:16-alpine"]
      I1 --> C1["Container: library_web"]
      I2 --> C2["Container: library_db"]
      C2 --- V[("Volume: pgdata")]
    end
    D <-- "pull" --> R["Registry: Docker Hub"]
```

### 3.3 Why Docker for this project

- **Same environment everywhere:** every group member, the instructor, and any server runs the same Python version, libraries and PostgreSQL version. This removes "it works on my machine" problems.
- **One-command setup:** `docker compose up --build -d` starts the web app and the database, with no manual PostgreSQL installation.
- **Isolation:** the database is reachable only from the internal Compose network, never from outside.
- **Easy reset and reproducibility:** `docker compose down -v` gives a clean slate; the next start re-creates the tables and sample data.

---

## 4. Docker Implementation

### 4.1 System architecture

```
 ┌──────────┐  http://localhost:8000   ┌──────────────────────────┐   db:5432    ┌──────────────────────┐
 │ Browser  │ ───────────────────────▶ │ web  (library_web)       │ ───────────▶ │ db  (library_db)     │
 └──────────┘  port mapping 8000:8000  │ Flask + Gunicorn :8000   │  network     │ PostgreSQL 16 :5432  │
                                       │ image: library-web:1.0   │  "backend"   │ volume: pgdata       │
                                       └──────────────────────────┘              └──────────────────────┘
```

The browser connects to the web container through the mapped port. The web container connects to the
database using the host name `db` (the Compose service name) over the private `backend` network.
The database publishes **no** port to the host. Its data lives in the `pgdata` named volume.

### 4.2 Dockerfile

```dockerfile
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 FLASK_APP=wsgi
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN sed -i 's/\r$//' docker-entrypoint.sh \
    && chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health', timeout=4).status == 200 else 1)"
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
```

| Instruction | Explanation |
|---|---|
| `FROM python:3.12-slim` | Starts from the official, small Python image from Docker Hub. |
| `ENV …` | `PYTHONUNBUFFERED=1` sends logs straight to `docker logs`; no `.pyc` files and no pip cache keep the image small. |
| `WORKDIR /app` | All following commands run in `/app` inside the image. |
| `COPY requirements.txt` + `RUN pip install` | Dependencies are installed **before** the code is copied. Docker caches this layer, so code-only changes rebuild in seconds. |
| `COPY . .` | Copies the source code. `.dockerignore` excludes `.env`, tests, docs and `.git`, so no secrets go into the image. |
| `RUN sed … useradd …` | Fixes Windows line endings in the start script and creates a non-root user. |
| `USER appuser` | The application does not run as root, which is a security best practice. |
| `EXPOSE 8000` | Documents the port the app listens on. |
| `HEALTHCHECK` | Docker calls `/health` regularly. `docker ps` shows `(healthy)` only while the app can reach the database. |
| `ENTRYPOINT` | `docker-entrypoint.sh` creates the tables (`flask init-db`), loads sample data if `SEED_DATA=true`, then starts the command below. |
| `CMD` | Starts the Gunicorn production server with 2 worker processes on port 8000. |

### 4.3 Docker Compose (`compose.yaml`)

```yaml
name: library-system
services:
  db:
    image: postgres:16-alpine
    container_name: library_db
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-library}
      POSTGRES_USER: ${POSTGRES_USER:-library}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in your .env file}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 10
    networks: [backend]

  web:
    build: { context: ., dockerfile: Dockerfile }
    image: library-web:1.0
    container_name: library_web
    restart: unless-stopped
    environment:
      POSTGRES_HOST: db
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?…}
      SECRET_KEY: ${SECRET_KEY:?…}
      # … plus POSTGRES_DB/USER/PORT, SEED_DATA, LOAN_DAYS, MAX_ACTIVE_LOANS, FINE_PER_DAY
    ports:
      - "${WEB_PORT:-8000}:8000"
    depends_on:
      db: { condition: service_healthy }
    networks: [backend]

  adminer:            # optional DB admin UI: docker compose --profile tools up -d
    image: adminer:4
    profiles: ["tools"]
    ports: ["8080:8080"]

volumes:
  pgdata:
networks:
  backend:
```

### 4.4 How each Docker requirement is met

| Requirement | Implementation |
|---|---|
| **Dockerfile** | `Dockerfile` (section 4.2) |
| **Docker image** | `library-web:1.0`, built with `docker build -t library-web:1.0 .` or `docker compose build` |
| **Docker container** | `library_web` (app) and `library_db` (database) |
| **Port mapping** | `ports: "${WEB_PORT:-8000}:8000"` maps host port 8000 to container port 8000. The host port can be changed in `.env` without editing the Compose file. |
| **Environment variables** | Database credentials, `SECRET_KEY` and library rules are read from `.env` and passed with `environment:`. `app/config.py` reads them with `os.getenv`. The `:?` syntax stops Compose with a clear message if a required secret is missing. |
| **No secrets in the repository** | `.env` is listed in `.gitignore` and `.dockerignore`. Only `.env.example`, which holds placeholders, is committed. |
| **Volumes** | **Named volume** `pgdata` → `/var/lib/postgresql/data` keeps the data when containers are removed. **Bind mount** `./app:/app/app` in `compose.dev.yaml` gives live code reload during development. |
| **Container lifecycle** | Demonstrated with `docker ps`, `docker inspect`, `docker logs`, `docker stop`, `docker start`, `docker rm` (section 6) |
| **Docker Compose / multi-container** | `web` + `db` services (plus optional `adminer`) on a shared network, with a health-based start-up order |

### 4.5 Application ↔ database communication

1. Compose creates the `library-system_backend` network and attaches both containers.
2. Docker's internal DNS resolves the service name `db` to the database container's IP address.
3. `app/config.py` builds the connection URL from the environment:
   `postgresql+psycopg://library:<password>@db:5432/library`
4. `depends_on: condition: service_healthy` starts `web` only after `pg_isready` succeeds inside `db`.
5. On start-up, `flask init-db` creates the tables (and retries if the database is still starting).
6. The page footer shows `Database postgresql @ db`, and `/health` returns `"database": "connected"`.

---

## 5. Software Design Pattern Implementation

### 5.1 Selected design pattern

**Repository Pattern** is the main pattern. It is supported by an **MVC-style structure** (Flask blueprints as
controllers, Jinja2 templates as views, SQLAlchemy models) and a **service layer** that receives its
repositories through **dependency injection**.

### 5.2 Purpose

The Repository Pattern **separates data-access code from business logic**. A repository works like a
collection of objects with methods such as `get()`, `add()`, `search()` and `count_active_for_member()`.
Code that uses a repository does not know or care how or where the data is stored.

### 5.3 Reason for selection

A library system is **data-heavy**: almost every feature reads or changes books, members or loans. It also has
real **business rules** (copy availability, loan limit, due dates, fines). Without a pattern, SQL queries and these
rules would be mixed inside the Flask route functions, which makes them hard to read, test and change.
The Repository Pattern fits because:

- it gives every database query one home (`app/repositories/`);
- the borrowing rules in `LibraryService` can be written in plain Python and **unit-tested without a database**;
- it matches the course's suggested use: *"Managing database operations in inventory or student information systems."*

### 5.4 Implementation

| Component | File | Responsibility |
|---|---|---|
| **Model** | `app/models.py` | `Book`, `Member`, `Loan` classes (database tables) |
| **Repository interfaces** | `app/repositories/base.py` | Abstract classes `Repository[T]`, `BookRepository`, `MemberRepository`, `LoanRepository` that define *what* operations exist |
| **Concrete repository (PostgreSQL)** | `app/repositories/sqlalchemy_repository.py` | Implements the interfaces with SQLAlchemy queries. This is the **only** file that queries the database. |
| **Concrete repository (in-memory)** | `app/repositories/memory_repository.py` | Implements the same interfaces with Python dictionaries; used in unit tests |
| **Service (business logic)** | `app/services/library_service.py` | `LibraryService` enforces the library rules using only the repository interfaces |
| **Composition root** | `app/services/__init__.py` | `get_library_service()` decides which repositories the service receives (SQLAlchemy for the web app) |
| **Controllers** | `app/routes/*.py` | Read the HTTP request, call the service, choose a template |
| **Views** | `app/templates/` | Jinja2 HTML pages |

**Request flow when a librarian lends a book:**
`POST /loans/borrow` → `routes/loans.py: borrow()` → `LibraryService.borrow_book()` → checks the rules using
`BookRepository.get()`, `LoanRepository.has_active_loan()` and `count_active_for_member()` → `LoanRepository.add()`
and `commit()` → `SqlAlchemyLoanRepository` runs the `INSERT`/`UPDATE` in PostgreSQL → redirect with a success message.

### 5.5 Code implementation

**(a) The interface: what a loan repository can do** (`app/repositories/base.py`)

```python
class Repository(ABC, Generic[T]):
    """Operations every repository supports, whatever the entity type."""
    @abstractmethod
    def get(self, entity_id: int) -> Optional[T]: ...
    @abstractmethod
    def add(self, entity: T) -> T: ...
    @abstractmethod
    def commit(self) -> None: ...
    # ... all(), delete(), count(), rollback()

class LoanRepository(Repository[Loan], ABC):
    @abstractmethod
    def count_active_for_member(self, member_id: int) -> int: ...
    @abstractmethod
    def has_active_loan(self, member_id: int, book_id: int) -> bool: ...
    @abstractmethod
    def list_by_status(self, status: str, today: date) -> list[Loan]: ...
```

*Explanation:* the abstract base classes only **declare** operations. `Generic[T]` lets one base class serve
books, members and loans.

**(b) The PostgreSQL implementation** (`app/repositories/sqlalchemy_repository.py`)

```python
class SqlAlchemyRepository:
    """Generic CRUD code shared by every SQLAlchemy repository (code reuse)."""
    model = None
    def __init__(self, session: Session):
        self.session = session
    def get(self, entity_id: int):
        return self.session.get(self.model, entity_id)
    def add(self, entity):
        self.session.add(entity)
        self.session.flush()
        return entity
    def commit(self) -> None:
        self.session.commit()

class SqlAlchemyLoanRepository(SqlAlchemyRepository, LoanRepository):
    model = Loan
    def count_active_for_member(self, member_id: int) -> int:
        return self._count(Loan.member_id == member_id, Loan.returned_on.is_(None))
    def list_by_status(self, status: str, today: date) -> list[Loan]:
        stmt = self._newest_first()
        if status == "overdue":
            stmt = stmt.where(Loan.returned_on.is_(None), Loan.due_date < today)
        # ... active / returned
        return list(self.session.scalars(stmt))
```

*Explanation:* all SQL lives here. Generic CRUD is written once in `SqlAlchemyRepository` and reused by the
book, member and loan repositories.

**(c) The business logic depends only on the interfaces** (`app/services/library_service.py`)

```python
class LibraryService:
    def __init__(self, books: BookRepository, members: MemberRepository,
                 loans: LoanRepository, *, loan_days=14, max_active_loans=3,
                 fine_per_day=Decimal("5.00"), clock=date.today):
        self.books, self.members, self.loans = books, members, loans
        ...

    def borrow_book(self, book_id: int, member_id: int) -> Loan:
        book = self.get_book(book_id)
        member = self.get_member(member_id)
        if book.available_copies <= 0:
            raise BusinessRuleError(f'No copies of "{book.title}" are available right now.')
        if self.loans.has_active_loan(member.id, book.id):
            raise BusinessRuleError(f"{member.full_name} already has a copy of this book.")
        if self.loans.count_active_for_member(member.id) >= self.max_active_loans:
            raise BusinessRuleError(f"... has reached the limit of {self.max_active_loans} borrowed books.")
        today = self.clock()
        loan = Loan(book_id=book.id, member_id=member.id, borrowed_on=today,
                    due_date=today + timedelta(days=self.loan_days))
        book.available_copies -= 1
        self.loans.add(loan)
        self.loans.commit()
        return loan
```

*Explanation:* there is no SQL and no SQLAlchemy import here, only calls such as `self.loans.has_active_loan(...)`.
The repositories are **injected** through the constructor.

**(d) Wiring for the web app** (`app/services/__init__.py`)

```python
def get_library_service() -> LibraryService:
    if "library_service" not in g:
        cfg = current_app.config
        g.library_service = LibraryService(
            books=SqlAlchemyBookRepository(db.session),
            members=SqlAlchemyMemberRepository(db.session),
            loans=SqlAlchemyLoanRepository(db.session),
            loan_days=cfg["LOAN_DAYS"], max_active_loans=cfg["MAX_ACTIVE_LOANS"],
            fine_per_day=cfg["FINE_PER_DAY"])
    return g.library_service
```

**(e) A thin controller** (`app/routes/loans.py`)

```python
@bp.route("/borrow", methods=["GET", "POST"])
def borrow():
    service = get_library_service()
    if request.method == "POST":
        try:
            loan = service.borrow_book(book_id=int(request.form.get("book_id") or 0),
                                       member_id=int(request.form.get("member_id") or 0))
            flash(f"Book borrowed. Due on {loan.due_date:%B %d, %Y}.", "success")
            return redirect(url_for("loans.index"))
        except (LibraryError, ValueError) as exc:
            ...
```

**(f) The same service with a different repository: unit tests** (`tests/test_library_service.py`)

```python
@pytest.fixture
def service(clock):
    return LibraryService(InMemoryBookRepository(), InMemoryMemberRepository(),
                          InMemoryLoanRepository(), loan_days=14, max_active_loans=2,
                          fine_per_day=Decimal("5.00"), clock=clock)

def test_late_return_charges_fine_per_day(service, clock):
    loan = service.borrow_book(add_book(service).id, add_member(service).id)
    clock.today += timedelta(days=17)          # 3 days late
    assert service.return_book(loan.id).fine == Decimal("15.00")
```

*Explanation:* this is the clearest proof that the pattern works. The **unchanged** `LibraryService` runs on
in-memory repositories, and all 12 business-rule tests finish in well under a second with no PostgreSQL.

### 5.6 Architecture diagram

```mermaid
classDiagram
    direction LR
    class LoansController {
        <<Flask blueprint>>
        borrow()
        return_book()
    }
    class LibraryService {
        -books: BookRepository
        -members: MemberRepository
        -loans: LoanRepository
        +borrow_book(book_id, member_id) Loan
        +return_book(loan_id) Loan
        +create_book(data) Book
        +dashboard_stats() dict
    }
    class Repository~T~ {
        <<abstract>>
        +get(id) T
        +all() list~T~
        +add(entity) T
        +delete(entity)
        +count() int
        +commit()
    }
    class BookRepository {
        <<abstract>>
        +search(term)
        +get_by_isbn(isbn)
    }
    class MemberRepository {
        <<abstract>>
        +search(term)
        +get_by_email(email)
    }
    class LoanRepository {
        <<abstract>>
        +list_by_status(status, today)
        +count_active_for_member(id)
        +has_active_loan(member_id, book_id)
    }
    class SqlAlchemyLoanRepository {
        -session: Session
    }
    class InMemoryLoanRepository {
        -_items: dict
    }
    class PostgreSQL {
        <<database container>>
    }

    LoansController --> LibraryService : calls
    LibraryService --> BookRepository : uses
    LibraryService --> MemberRepository : uses
    LibraryService --> LoanRepository : uses
    Repository <|-- BookRepository
    Repository <|-- MemberRepository
    Repository <|-- LoanRepository
    LoanRepository <|.. SqlAlchemyLoanRepository : implements
    LoanRepository <|.. InMemoryLoanRepository : implements
    SqlAlchemyLoanRepository --> PostgreSQL : SQL queries
```

*(Books and members have the same pair of implementations, `SqlAlchemyBookRepository`/`InMemoryBookRepository`
and so on; only the loan pair is drawn to keep the diagram readable.)*

**Layered view (MVC + Repository):**

```
 Browser
    │ HTTP
    ▼
 ┌──────────────────────────┐      ┌───────────────────────┐
 │ Controllers  routes/*.py │ ───▶ │ Views  templates/*.html│
 └────────────┬─────────────┘      └───────────────────────┘
              ▼
 ┌──────────────────────────┐
 │ Service  LibraryService  │   business rules (no SQL)
 └────────────┬─────────────┘
              ▼  depends on interfaces only
 ┌──────────────────────────┐
 │ Repository interfaces    │   repositories/base.py
 └──────┬────────────┬──────┘
        ▼            ▼
 SqlAlchemy…Repository   InMemory…Repository
        │                  (unit tests)
        ▼
 PostgreSQL container
```

### 5.7 Benefits and limitations

**Benefits**

| Benefit | Evidence in this project |
|---|---|
| **Separation of concerns / organization** | SQL appears only in `sqlalchemy_repository.py`, rules only in `library_service.py`, HTTP handling only in `routes/`. Each file has one job. |
| **Testability** | The 12 business-rule tests use in-memory repositories: no database, no Docker, fast. An injectable `clock` lets tests simulate late returns. |
| **Flexibility** | Switching to another database or ORM, or adding caching, means writing a new repository class. The service and controllers do not change. |
| **Reusability** | Generic CRUD (`get`, `add`, `delete`, `count`, `commit`) is written once in `SqlAlchemyRepository` / `InMemoryRepository` and inherited by every entity repository. |
| **Maintainability** | A query bug, such as the overdue filter, is fixed in exactly one method. A rule change, such as the loan limit, is made in exactly one place (or in `.env`). |

**Limitations**

| Limitation | Notes |
|---|---|
| More files and classes | A small CRUD app could put queries directly in the routes. The pattern adds interfaces, two implementations and a composition root. |
| Duplicated query logic | Each query is written twice (SQL and in-memory), and the two must behave the same. Page tests against a real database (`tests/test_routes.py`) help catch differences. |
| Leaky abstraction | The models are SQLAlchemy classes, so the service still uses ORM objects, and lazy-loaded relationships (`loan.book`) work only with the SQL repository. |
| Transaction handling | `commit()` lives on the repositories and all of them share one session. A full *Unit of Work* pattern would model transactions more explicitly. |

---

## 6. Testing and Results

### 6.1 Automated tests

| Test file | What it tests | Result |
|---|---|---|
| `tests/test_library_service.py` | 12 business-rule tests on in-memory repositories (borrow, limits, duplicates, fines, returns, deletes, search) | ✅ passed |
| `tests/test_routes.py` | 16 web tests: every page loads, `/health`, the borrow and register flows, validation errors, 404 | ✅ passed |
| **Total** | `pytest` → **28 passed** | ✅ |

`[Screenshot: terminal showing "28 passed"]`

### 6.2 Docker test results

| # | Test | Command / action | Expected result | Result |
|---|---|---|---|---|
| 1 | Check versions | `docker --version`, `docker compose version` | Versions printed | ✅ |
| 2 | Build image | `docker compose build` / `docker build -t library-web:1.0 .` | Image `library-web:1.0` created (~244 MB) | ✅ |
| 3 | Start services | `docker compose up --build -d` | `library_db` and `library_web` started | ✅ |
| 4 | Health / start order | `docker compose ps` | Both containers `(healthy)`; web started after db was healthy | ✅ |
| 5 | Port mapping | Open `http://localhost:8000` | Dashboard loads | ✅ |
| 6 | App ↔ DB communication | Open `/health` | `{"database":"connected","database_host":"db",…}` | ✅ |
| 7 | CRUD in the browser | Add/edit/delete a book and a member; borrow and return a book | Changes saved; rules enforced with messages | ✅ |
| 8 | Data in PostgreSQL | `docker compose exec db psql -U library -d library -c "SELECT …"` | New rows visible | ✅ |
| 9 | Volume persistence | Add a book → `docker compose down` → `docker compose up -d` | Book still present; log says "skipping seed" | ✅ |
| 10 | Lifecycle | `docker stop/start/inspect/logs/rm library_web` | Each command behaves as expected | ✅ |
| 11 | Secrets | Start without `.env` | Compose refuses to start: "required variable … is missing a value: Set … in your .env file" | ✅ |

### 6.3 Screenshots

_Add each screenshot under its heading._

1. `[Screenshot: docker --version and docker compose version]`
2. `[Screenshot: docker compose up --build -d output (image build)]`
3. `[Screenshot: docker images showing library-web:1.0]`
4. `[Screenshot: docker compose ps / docker ps showing both containers healthy and port 0.0.0.0:8000->8000/tcp]`
5. `[Screenshot: browser at http://localhost:8000 (dashboard)]`
6. `[Screenshot: Books page, Members page, Borrow page, Loans page]`
7. `[Screenshot: business rule message, e.g. "has reached the limit of 3 borrowed books"]`
8. `[Screenshot: /health JSON]`
9. `[Screenshot: docker volume ls and docker volume inspect library-system_pgdata]`
10. `[Screenshot: persistence test: data still present after down/up]`
11. `[Screenshot: docker logs library_web]`
12. `[Screenshot: docker inspect library_web (Ports / Env / Networks section)]`
13. `[Screenshot: docker stop / start / rm commands]`
14. `[Screenshot: repository code in VS Code (base.py and sqlalchemy_repository.py)]`
15. `[Screenshot: pytest 28 passed]`

---

## 7. Docker in Modern Software Development

- **DevOps:** the same image runs on a developer laptop, a test server and production. The Dockerfile and
  `compose.yaml` are "infrastructure as code", reviewed and versioned in Git like any other code.
- **CI/CD:** a pipeline (for example GitHub Actions) can run `docker build`, run `pytest` inside the image, push the
  image to a registry (Docker Hub / GHCR), and deploy it. Each build is reproducible and tagged (`library-web:1.0`).
- **Microservices:** each service runs in its own container with its own dependencies and can be scaled or updated
  separately. Our project already separates the web tier and the data tier. Adding a service, such as an email
  notifier, would mean adding one more entry to `compose.yaml`.

---

## 8. Advantages and Limitations of Docker for This Project

**Advantages**

- Consistent, portable environment: one command to run on Windows, macOS or Linux.
- No manual PostgreSQL installation or configuration.
- Data persists in a named volume, independent of the container's life.
- The database is isolated on a private network, with secrets kept in `.env`.
- Health checks and `depends_on` give a reliable start-up order and visible health status.
- Fast rebuilds thanks to layer caching; easy cleanup (`docker compose down -v`).

**Limitations**

- Docker Desktop needs virtualization (WSL 2 on Windows) and uses noticeable RAM and disk.
- Learning curve: images, layers, volumes, networks and Compose syntax.
- Port conflicts with other local services (fixed here by the `WEB_PORT` variable).
- Bind mounts on Windows can be slower, and file permissions or line endings need care (handled in the Dockerfile and `.gitattributes`).
- Docker Compose on one host is not a full production orchestrator. Scaling across many servers needs tools such as Kubernetes or Docker Swarm.
- Database backups are still our responsibility (e.g. `docker compose exec db pg_dump …`).

---

## 9. Conclusion

The group built a working Library Management System and deployed it as a two-container application with Docker
Compose: a Flask/Gunicorn web container and a PostgreSQL database container, connected by a private network, with
persistent storage in a named volume and configuration through environment variables. The **Repository Pattern**
keeps data access separate from the library's business rules. This made the code easier to organize, let the rules
be unit-tested without a database, and makes future changes to storage or rules simpler and safer.

---

## Appendix A: Setup instructions

See `README.md` in the repository: copy `.env.example` to `.env`, set the password and secret key, run
`docker compose up --build -d`, and open http://localhost:8000.

## Appendix B: Group members' contributions

| Member | Contributions |
|---|---|
| _Member 1_ | _e.g. Repository and service layer, unit tests_ |
| _Member 2_ | _e.g. Dockerfile, Compose, deployment testing_ |
| _Member 3_ | _e.g. Templates/UI, documentation, demo video_ |

---

## Appendix C: Final Submission Checklist

- [ ] GitHub repository contains source code, `Dockerfile`, `compose.yaml`, `.env.example`, `README.md`, tests and this documentation.
- [ ] PDF includes all seven items of the Software Design Pattern Implementation section.
- [ ] Screenshots prove image build, running containers, port mapping, named volume, browser access, health/database connectivity and lifecycle commands.
- [ ] Demo is uploaded to YouTube as Public or Unlisted.
- [ ] The classroom submission contains the YouTube link, not a raw `.mp4` file.
- [ ] The GitHub repository and PDF list all three group members.
- [ ] No real password or `SECRET_KEY` is committed. Only `.env.example` placeholders are included.
