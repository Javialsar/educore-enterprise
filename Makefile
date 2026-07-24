.PHONY: help install test test-backend build-frontend verify up down logs clean

help:
	@echo "EduCore AI development commands"
	@echo "  make install         Install backend and frontend dependencies"
	@echo "  make test            Run backend tests"
	@echo "  make build-frontend  Build the frontend"
	@echo "  make verify          Run all validation gates"
	@echo "  make up              Start the local stack"
	@echo "  make down            Stop the local stack"

install:
	python -m pip install -r backend/requirements.txt
	cd frontend && npm ci

test: test-backend

test-backend:
	cd backend && python -m pytest -q

build-frontend:
	cd frontend && npm ci && npm run build

verify:
	python -m compileall -q backend/app
	cd backend && python -m pytest -q
	cd frontend && npm ci && npm run build

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf frontend/dist frontend/node_modules backend/.pytest_cache
