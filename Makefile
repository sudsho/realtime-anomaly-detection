.PHONY: install smoke train run-producer run-consumer api test fmt up down

install:
	pip install -r requirements.txt

smoke:
	python scripts/smoke.py

train:
	python -m src.train --config configs/default.yaml

run-producer:
	python -m src.producer --config configs/default.yaml

run-consumer:
	python -m src.consumer --config configs/default.yaml

api:
	uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest -q

up:
	docker-compose -f monitoring/docker-compose.yml up -d

down:
	docker-compose -f monitoring/docker-compose.yml down
