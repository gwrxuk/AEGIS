.PHONY: help build up down logs restart clean proto test lint

# Default target
help:
	@echo "AEGIS - AI-Enhanced Growth & Intelligence System"
	@echo ""
	@echo "Usage:"
	@echo "  make build     - Build all Docker images"
	@echo "  make up        - Start all services"
	@echo "  make down      - Stop all services"
	@echo "  make restart   - Restart all services"
	@echo "  make logs      - View logs (follow mode)"
	@echo "  make clean     - Remove containers, volumes, and images"
	@echo "  make proto     - Generate gRPC code from proto files"
	@echo "  make test      - Run tests"
	@echo "  make lint      - Run linters"
	@echo ""

# Build all images
build:
	docker-compose build

# Start all services
up:
	docker-compose up -d

# Start with build
up-build:
	docker-compose up -d --build

# Stop all services
down:
	docker-compose down

# Stop and remove volumes
down-v:
	docker-compose down -v

# Restart services
restart: down up

# View logs
logs:
	docker-compose logs -f

# View logs for specific service
logs-%:
	docker-compose logs -f $*

# Clean everything
clean:
	docker-compose down -v --rmi all --remove-orphans
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true

# Generate proto files
proto:
	@mkdir -p generated
	python -m grpc_tools.protoc \
		-I./protos \
		--python_out=./generated \
		--grpc_python_out=./generated \
		./protos/*.proto
	@echo "Proto files generated in ./generated"

# Start only infrastructure
infra:
	docker-compose up -d postgres redis

# Start gateway for local development
gateway-dev:
	cd gateway && uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Database shell
db-shell:
	docker-compose exec postgres psql -U aegis -d aegis

# Redis CLI
redis-cli:
	docker-compose exec redis redis-cli

# Check service health
health:
	@echo "Checking service health..."
	@curl -s http://localhost:8000/health | python -m json.tool || echo "Gateway not responding"

# Run tests
test:
	@echo "Running tests..."
	pytest tests/ -v

# Run linters
lint:
	@echo "Running linters..."
	ruff check .
	mypy .

# Format code
format:
	@echo "Formatting code..."
	ruff format .

# Show running services
ps:
	docker-compose ps

# Pull latest images
pull:
	docker-compose pull

