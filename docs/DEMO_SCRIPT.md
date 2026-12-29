# Demonstration Video Script

Target length: **12–18 minutes**. Steps follow section VI of the project guidelines (items 1–17).
Suggested split: **Member 1** = Part A (system + design pattern), **Member 2** = Part B (Docker build and run),
**Member 3** = Part C (lifecycle, persistence, wrap-up). Everyone should be able to explain every part.

## Before recording

- [ ] Start Docker Desktop and wait for "Engine running".
- [ ] **Free port 8000**: another project's container (`rag_backend`) is using it on this machine. Stop it with
      `docker stop rag_backend`, **or** set `WEB_PORT=8001` in `.env` and use http://localhost:8001 throughout.
- [ ] Start from a clean state: `docker compose down -v` and `docker rmi library-web:1.0` (so the build is shown from scratch).
- [ ] Make sure `.env` exists (do **not** show its contents on screen; show `.env.example` instead).
- [ ] Open VS Code with the project, a terminal (PowerShell), and a browser.
- [ ] Increase the terminal and editor font size so the recording is readable.
- [ ] Have the diagrams ready (docs/DOCUMENTATION.md section 5.6, or exported PNGs from mermaid.live).

---

## Part A: System and design pattern (≈ 5–6 min)

**1. Introduce the system** *(show the README)*
> "Our project is a Library Management System. It manages the book collection, registered members, and the
> borrowing and returning of books. It enforces library rules: a member can borrow at most three books, the loan
> period is 14 days, and late returns are fined five pesos per day. It runs as two Docker containers: a Flask web
> app and a PostgreSQL database."

**2. Name the design pattern**
> "Our main software design pattern is the **Repository Pattern**, used together with an MVC-style structure and a
> service layer."

**3. Purpose and why it fits**
> "A repository separates data access from business logic. The rest of the app asks a repository for objects, for
> example 'how many active loans does this member have?', without knowing about SQL or PostgreSQL. A library system
> is data-heavy and has real rules, so keeping the queries in one place and the rules in another makes the code
> easier to read, test and change."

**4. Show the diagram** *(class diagram, section 5.6)*
> "The controller calls LibraryService. LibraryService depends only on the abstract repository interfaces. There are
> two implementations: SqlAlchemy repositories that talk to PostgreSQL, and in-memory repositories used in testing."

**5. Show the source code** *(open each file; highlight the lines)*
1. `app/repositories/base.py`: "These abstract classes only declare operations: get, add, count_active_for_member, has_active_loan."
2. `app/repositories/sqlalchemy_repository.py`: "This is the only file with database queries. Generic CRUD is written once and reused by all three repositories."
3. `app/services/library_service.py` → `borrow_book()`: "The business rules. Notice there's no SQL here, only repository calls. The repositories are passed into the constructor."
4. `app/services/__init__.py` → `get_library_service()`: "This is where the web app plugs in the PostgreSQL repositories."
5. `app/routes/loans.py` → `borrow()`: "The controller is thin: it reads the form, calls the service, and shows a message."
6. `app/repositories/memory_repository.py` and `tests/test_library_service.py`: "Same interfaces, plain dictionaries."

**6. Demonstrate it working** *(do this after the app is running in Part B, or run the tests now)*
- Run `pytest -q` → **28 passed**.
  > "These tests run the exact same LibraryService on in-memory repositories, with no database. That is only possible because of the Repository Pattern."
- In the browser (after Part B): borrow books for one member until the limit message appears:
  *"… has reached the limit of 3 borrowed books."* Then return an overdue book → a fine message appears.

**7. Benefits**
> "Organization: each layer has one job. Flexibility: changing the database means writing a new repository, and the
> service doesn't change. Reusability: generic CRUD is inherited. Maintainability and testability: rules are
> tested in milliseconds. The limitation is more classes, and queries are written twice."

---

## Part B: Docker build and run (≈ 5–6 min)

**8. Containerization and why Docker**
> "A container packages an application with everything it needs (Python, libraries, configuration) and shares the
> host's kernel. That makes it much lighter than a virtual machine, which runs a whole guest OS. We use Docker so
> the app runs the same on every member's laptop and on the instructor's machine, with one command and no manual
> PostgreSQL install."

**9. Explain the Dockerfile** *(open `Dockerfile`, go line by line: see DOCUMENTATION 4.2)*
Key points: slim base image · dependencies installed before the code is copied (layer cache) · `.dockerignore` keeps
`.env` out · non-root user · `EXPOSE 8000` · `HEALTHCHECK` · entrypoint creates the tables · Gunicorn production server.

Then open `compose.yaml`: two services, `${…}` variables from `.env`, `ports`, `pgdata` volume, `backend` network,
`depends_on: service_healthy`, and the database has no published port.
Show `.env.example` and `.gitignore`: "Real passwords are in `.env`, which is never committed."

**10. Build the image**
```powershell
docker --version
docker compose version
docker build -t library-web:1.0 .
docker images
```

**11. Run with Docker Compose**
```powershell
docker compose up --build -d
docker compose ps
```
> "The database starts first. Compose waits for its health check, then starts the web app."

**12. Show running containers with the Docker CLI**
```powershell
docker ps
```
Point at: names `library_web` / `library_db`, status `(healthy)`, ports `0.0.0.0:8000->8000/tcp`.

**13. Port mapping and browser access**
> "Port 8000 on my computer is mapped to port 8000 inside the web container."
- Open http://localhost:8000 → dashboard.
- Quick tour: Books (search "rizal", add a book), Members (register a member, note the card number), Borrow a book, Loans tabs (Active / Overdue / Returned), return a book.
- Now do the design-pattern demo from step 6 (loan limit, late-return fine).

**16. Application ↔ database communication**
- Point at the page footer: `Container <id> · Database postgresql @ db`.
- Open http://localhost:8000/health → `"database": "connected", "database_host": "db"`.
- Show the book you just added directly in PostgreSQL:
```powershell
docker compose exec db psql -U library -d library -c "SELECT id, title, available_copies FROM books ORDER BY id DESC LIMIT 5;"
```
> "The web container reaches the database by the service name `db` over the Compose network."

---

## Part C: Volumes, lifecycle, wrap-up (≈ 3–5 min)

**14. Volume management and persistence**
```powershell
docker volume ls
docker volume inspect library-system_pgdata
docker compose down          # containers are removed...
docker ps -a                 # ...they're gone
docker compose up -d         # recreate them
```
Refresh the browser: the book and member you added are still there.
`docker compose logs web` → "Database already has data; skipping seed."
> "The database files live in the named volume `pgdata`, not inside the container, so removing containers doesn't
> delete data. Only `docker compose down -v` deletes the volume." *(Optional: mention the bind mount in `compose.dev.yaml` for live reload.)*

**15. Container lifecycle**
```powershell
docker inspect library_web                                    # scroll to Ports, Env, Networks, Mounts
docker inspect -f "{{json .NetworkSettings.Ports}}" library_web
docker logs library_web                                       # startup + access logs
docker stop library_web
docker ps -a                                                  # status: Exited
#   (refresh the browser: the site is unreachable)
docker start library_web
docker ps                                                     # Up again (health: starting → healthy)
docker stop library_web
docker rm library_web
docker ps -a                                                  # container removed
docker compose up -d                                          # recreated from the image
docker compose logs --tail 20
```

**17. Advantages and limitations of Docker** *(see DOCUMENTATION section 8)*
> "Advantages: consistent and portable environment, one-command setup, isolation, persistent volumes, health
> checks, and fast rebuilds. Limitations: Docker Desktop needs virtualization and memory, there's a learning curve,
> ports can conflict, Windows line endings and bind-mount speed need care, and Compose on one machine isn't full
> production orchestration."

**Closing**
```powershell
docker compose down
```
> "That concludes our demonstration of the Dockerized Library Management System. Thank you."

---

## Quick command cheat-sheet

| Purpose | Command |
|---|---|
| Versions | `docker --version` · `docker compose version` |
| Build image | `docker build -t library-web:1.0 .` |
| List images | `docker images` |
| Start everything | `docker compose up --build -d` |
| Services status | `docker compose ps` |
| Running / all containers | `docker ps` · `docker ps -a` |
| Logs | `docker logs library_web` · `docker compose logs -f web` |
| Inspect | `docker inspect library_web` |
| Stop / start / remove | `docker stop library_web` · `docker start library_web` · `docker rm library_web` |
| SQL in the DB container | `docker compose exec db psql -U library -d library` |
| Volumes | `docker volume ls` · `docker volume inspect library-system_pgdata` |
| Optional DB admin UI | `docker compose --profile tools up -d` → http://localhost:8080 (server `db`) |
| Stop everything | `docker compose down` (keep data) · `docker compose down -v` (delete data) |
