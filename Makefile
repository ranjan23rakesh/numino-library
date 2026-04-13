.PHONY: help up down build logs ps restart clean \
        seed sample-client migrate revision \
        test test-backend test-frontend lint lint-backend lint-frontend \
        backend-shell db-shell

help:
	@echo "Neighborhood Library Service — Makefile targets"
	@echo ""
	@echo "  make up              Start all services (build if needed)"
	@echo "  make down            Stop all services"
	@echo "  make build           Rebuild images"
	@echo "  make logs            Tail logs"
	@echo "  make ps              Show running containers"
	@echo "  make restart         Restart services"
	@echo "  make clean           Stop + remove volumes (destroys DB data)"
	@echo ""
	@echo "  make seed            Load sample data"
	@echo "  make sample-client   Run the end-to-end API demo script"
	@echo "  make migrate         Apply pending Alembic migrations"
	@echo "  make revision m='msg' Create a new Alembic revision"
	@echo ""
	@echo "  make test            Run all tests"
	@echo "  make test-backend    Run backend pytest"
	@echo "  make test-frontend   Run frontend tests"
	@echo "  make lint            Run all linters"
	@echo ""
	@echo "  make backend-shell   Open a shell in the backend container"
	@echo "  make db-shell        Open psql in the db container"

up:
	docker compose up --build -d
	@echo "Backend: http://localhost:8000/docs"
	@echo "Frontend: http://localhost:3000"

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

ps:
	docker compose ps

restart:
	docker compose restart

clean:
	docker compose down -v

seed:
	docker compose run --rm backend python -m scripts.seed

sample-client:
	docker compose run --rm backend python -m scripts.sample_client

migrate:
	docker compose run --rm backend alembic upgrade head

revision:
	@if [ -z "$(m)" ]; then echo "Usage: make revision m='your message'"; exit 1; fi
	docker compose run --rm backend alembic revision --autogenerate -m "$(m)"

test: test-backend test-frontend

test-backend:
	docker compose run --rm backend pytest -v

test-frontend:
	docker compose run --rm frontend npm test

lint: lint-backend lint-frontend

lint-backend:
	docker compose run --rm backend ruff check app tests scripts

lint-frontend:
	docker compose run --rm frontend npm run lint

backend-shell:
	docker compose exec backend /bin/sh

db-shell:
	docker compose exec db psql -U $${POSTGRES_USER:-library} -d $${POSTGRES_DB:-library}
