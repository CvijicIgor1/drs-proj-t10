# Running Engine tests

Engine tests require PostgreSQL; SQLite is intentionally not supported. Set
`TEST_DATABASE_URL` to a dedicated PostgreSQL database whose name ends in
`_test` (the supplied `.env.example` uses `planinarska_test`). The configured
PostgreSQL user must be allowed to create databases when that database does
not already exist. Never point `TEST_DATABASE_URL` at a database containing
development or other data: the test fixture recreates the registered test
tables before and after the test session.

Docker Compose expects a local `.env` file. Create it from `.env.example` and
adjust its credentials before running the commands below; do not commit real
credentials.

Run the suite twice to check that tests are isolated and repeatable:

```bash
docker compose build engine
docker compose run --rm engine pytest
docker compose run --rm engine pytest
```