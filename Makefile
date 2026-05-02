.PHONY: up down logs shell init seed clean restart test dev

up:
	docker-compose up -d
	@echo "Waiting for Qdrant to be ready..."
	sleep 5
	@echo "Backend running at http://localhost:8000"
	@echo "Qdrant dashboard at http://localhost:6333/dashboard"

down:
	docker-compose down

logs:
	docker-compose logs -f backend

shell:
	docker-compose exec backend bash

init:
	docker-compose exec backend python scripts/init_qdrant.py

seed:
	docker-compose exec backend python scripts/seed_demo_data.py

clean:
	docker-compose down -v
	rm -rf uploads/*

restart: down up

test:
	docker-compose exec backend pytest tests/ -v

# Development helper
dev:
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
