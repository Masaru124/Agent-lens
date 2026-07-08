.PHONY: setup run test lint docker-up docker-down

setup:
	cd server && pip install -r requirements.txt
	cd server && pip install -e .

run:
	python -m uvicorn agentlens.main:app --host 0.0.0.0 --port 8340 --reload --app-dir server

test:
	cd server && pytest tests/ -v

lint:
	black --check server/
	flake8 server/

docker-up:
	docker compose up -d

docker-down:
	docker compose down
