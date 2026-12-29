# Demonstration Video Script

Target length: **12-18 minutes**. Suggested participants:

- Member 1: system overview and design pattern
- Member 2: Docker build and application run
- Member 3: volume, lifecycle, database, and Docker summary

## Before Recording

- Start Docker Desktop and wait for "Engine running".
- Copy `.env.example` to `.env` and set local secrets.
- Do not show the contents of `.env` on camera.
- Open VS Code, a terminal, browser, and the project documentation.
- Use `docker compose down -v` for a clean database before the final run.

## Part A: Design Pattern

1. Introduce the Library Management System and its book, member, loan, fine, and dashboard features.
2. Name the selected pattern: **Repository Pattern**, with MVC structure and a service layer.
3. Explain its purpose: separate database operations from business rules.
4. Show `app/repositories/base.py` and explain the abstract repository interfaces.
5. Show `app/repositories/sqlalchemy_repository.py` and explain the PostgreSQL implementation.
6. Show `app/services/library_service.py` and demonstrate `borrow_book()` and `return_book()`.
7. Show `app/services/__init__.py` as the composition root that injects SQLAlchemy repositories.
8. Show `app/routes/loans.py` and explain that the controller delegates to the service.
9. Show `tests/test_library_service.py` and the in-memory repository implementation.
10. Run `pytest -q` and state the test result.
11. Demonstrate one loan-limit rule and one late-return fine in the browser.
12. Explain the benefits and limitations of the Repository Pattern.

## Part B: Docker Build and Run

13. Explain that Docker packages the app and dependencies while containers share the host kernel.
14. Open `Dockerfile` and explain the base image, dependency cache, non-root user, health check, entrypoint, and Gunicorn command.
15. Open `compose.yaml` and explain the `web` and `db` services, private network, port mapping, environment variables, health check, and named volume.
16. Show `.env.example` and `.gitignore`; explain that `.env` is never committed.
17. Run:

```powershell
docker --version
docker compose version
docker build -t library-web:1.0 .
docker images
docker compose up --build -d
docker compose ps
docker ps
```

18. Explain that Docker starts the database first and waits for it to become healthy.
19. Open `http://localhost:8000` or the configured `WEB_PORT`.
20. Demonstrate the dashboard, books, members, borrowing, return, and validation messages.
21. Open `http://localhost:8000/health`.
22. Show database connectivity with:

```powershell
docker compose exec db psql -U library -d library -c "SELECT id, title, available_copies FROM books;"
```

## Part C: Persistence and Lifecycle

23. Show `docker volume ls` and `docker volume inspect library-system_pgdata`.
24. Add a book or member in the browser.
25. Run `docker compose down`, then `docker compose up -d`.
26. Refresh the browser and show that the data remains.
27. Demonstrate logs and inspection:

```powershell
docker logs library_web
docker inspect library_web
docker inspect -f "{{json .NetworkSettings.Ports}}" library_web
```

28. Demonstrate lifecycle commands:

```powershell
docker stop library_web
docker ps -a
docker start library_web
docker ps
docker stop library_web
docker rm library_web
docker compose up -d
```

29. Explain Docker advantages: consistency, isolation, portability, fast setup, data persistence, health checks, and layer caching.
30. Explain limitations: Docker Desktop resources, learning curve, port conflicts, Windows bind-mount behavior, and the need for Kubernetes or a production orchestrator at larger scale.
31. End with `docker compose down` or leave the app running for the instructor.

## Final Checklist

- Public or Unlisted YouTube link
- Repository URL
- PDF documentation
- All three group member names and contributions
- Image build screenshot
- Running containers and port mapping screenshot
- Browser screenshot
- Volume screenshot
- Health/database screenshot
- Logs and lifecycle screenshot
- No `.env` or real secret in GitHub
