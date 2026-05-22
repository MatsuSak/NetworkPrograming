.PHONY: up down logs test clean setup

# .env がなければ .env.example からコピー
setup:
	@test -f .env || cp .env.example .env
	@echo ".env ready"

up: setup
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

test:
	docker run --rm --network container:api -v "$$(pwd)/tests:/app/tests" -w /app python:3.12-slim sh -c "pip install -q pytest httpx && pytest -v tests/"

clean:
	docker compose down -v --rmi local
	@echo "Cleaned up containers, volumes, and images"

# Individual services
api-logs:
	docker compose logs -f api

mqtt-logs:
	docker compose logs -f mqtt-subscriber

dashboard-logs:
	docker compose logs -f dashboard

restart-%:
	docker compose restart $*
