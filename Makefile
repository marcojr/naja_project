.PHONY: install setup test lint run clean help docker-up docker-down mcp-build mcp-start mcp-stop mcp-restart mcp-status mcp-health mcp-logs mcp-test mcp-clean

# Default target
help:
	@echo "Available commands:"
	@echo "  install      - Install dependencies with Poetry"
	@echo "  setup        - Full setup (install + initialize)"
	@echo "  test         - Run tests"
	@echo "  lint         - Run linting (black, isort, mypy)"
	@echo "  format       - Format code (black, isort)"
	@echo "  run          - Run FastAPI server"
	@echo "  docker-up    - Start Docker services (Weaviate)"
	@echo "  docker-down  - Stop Docker services"
	@echo "  clean        - Clean Python cache files"
	@echo ""
	@echo "RAG Maintenance:"
	@echo "  rag-rebuild  - Rebuild local embeddings from context_base"
	@echo "  rag-reindex  - Recreate schema and reindex Weaviate"
	@echo "  rag-all      - Rebuild embeddings and reindex Weaviate"
	@echo ""
	@echo "MCP Container Management:"
	@echo "  mcp-build    - Build all MCP service images"
	@echo "  mcp-start    - Start all MCP services"
	@echo "  mcp-stop     - Stop all MCP services" 
	@echo "  mcp-restart  - Restart all MCP services"
	@echo "  mcp-status   - Show MCP service status"
	@echo "  mcp-health   - Check MCP service health"
	@echo "  mcp-logs     - Show MCP service logs"
	@echo "  mcp-test     - Run MCP integration tests"
	@echo "  mcp-clean    - Clean up MCP containers and volumes"

# Install dependencies
install:
	@echo "📦 Installing dependencies with Poetry..."
	poetry install

# Full setup
setup: install
	@echo "🚀 Setting up LLM Knowledge Summarizer..."
	poetry run python scripts/setup.py

# Run tests
test:
	@echo "🧪 Running tests..."
	poetry run pytest tests/ -v

# Linting
lint:
	@echo "🔍 Running linting..."
	poetry run black --check src/ tests/
	poetry run isort --check-only src/ tests/
	poetry run mypy src/

# Format code
format:
	@echo "✨ Formatting code..."
	poetry run black src/ tests/
	poetry run isort src/ tests/

# Run FastAPI server
run:
	@echo "🌟 Starting FastAPI server..."
	poetry run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# RAG maintenance helpers
rag-rebuild:
	@echo "🧱 Rebuilding embeddings..."
	python scripts/rag_maintenance.py --action rebuild-embeddings

rag-reindex:
	@echo "🏗️  Reindexing Weaviate..."
	python scripts/rag_maintenance.py --action reindex-weaviate

rag-all:
	@echo "🔄 Rebuild embeddings and reindex Weaviate..."
	python scripts/rag_maintenance.py --action all

# Start Docker services
docker-up:
	@echo "🐳 Starting Docker services..."
	docker-compose up -d

# Stop Docker services
docker-down:
	@echo "🛑 Stopping Docker services..."
	docker-compose down

# Clean Python cache
clean:
	@echo "🧹 Cleaning Python cache..."
	find . -type d -name __pycache__ -delete
	find . -name "*.pyc" -delete
	find . -name "*.pyo" -delete
	find . -name "*.pyd" -delete
	find . -name ".coverage" -delete
	find . -name "pytest_cache" -delete

# MCP Container Management
MCP_COMPOSE_FILE = docker-compose.yml
MCP_PROJECT_NAME = naja-mcp

# Build all MCP services
mcp-build:
	@echo "🏗️  Building MCP services..."
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) build --parallel

# Start all MCP services
mcp-start:
	@echo "🚀 Starting MCP services..."
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) up -d
	@echo "⏳ Waiting for services to start..."
	@sleep 30
	@$(MAKE) mcp-health

# Stop all MCP services
mcp-stop:
	@echo "🛑 Stopping MCP services..."
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) down

# Restart all MCP services
mcp-restart: mcp-stop mcp-start

# Show MCP service status
mcp-status:
	@echo "📊 Service status:"
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) ps
	@echo ""
	@echo "📈 Resource usage:"
	@docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" $$(docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) ps -q)

# Check MCP service health
mcp-health:
	@echo "🏥 Checking service health..."
	@curl -s -f http://localhost:8000/health && echo "✅ Service Registry (8000)" || echo "❌ Service Registry (8000)"
	@curl -s -f http://localhost:8001/health && echo "✅ Data Processor (8001)" || echo "❌ Data Processor (8001)"  
	@curl -s -f http://localhost:8002/health && echo "✅ RAG Context (8002)" || echo "❌ RAG Context (8002)"
	@curl -s -f http://localhost:8003/health && echo "✅ LLM Summarizer (8003)" || echo "❌ LLM Summarizer (8003)"
	@curl -s -f http://localhost:8004/health && echo "✅ Quality Evaluator (8004)" || echo "❌ Quality Evaluator (8004)"
	@curl -s -f http://localhost:8005/health && echo "✅ API Gateway (8005)" || echo "❌ API Gateway (8005)"

# Show MCP service logs
mcp-logs:
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) logs -f

# Run MCP integration tests
mcp-test:
	@echo "🧪 Running MCP integration tests..."
	python -m pytest mcp/tests/test_mcp_integration.py -v

# Test commands for organized test structure
test-all:
	@echo "🧪 Running all tests..."
	python -m pytest tests/ -v

test-unit:
	@echo "🔬 Running unit tests..."
	python -m pytest tests/unit/ -v

test-integration:
	@echo "🔗 Running integration tests..."
	python -m pytest tests/integration/ -v

test-rag:
	@echo "🧠 Running RAG tests..."
	python -m pytest tests/rag/ -v

test-phase:
	@echo "📊 Running phase tests..."
	python -m pytest tests/phase_tests/ -v

test-experimental:
	@echo "🧪 Running experimental tests..."
	python -m pytest tests/experimental/ -v

test-coverage:
	@echo "📈 Running tests with coverage..."
	python -m pytest tests/ --cov=src --cov-report=html --cov-report=term

# Clean up MCP containers and volumes
mcp-clean:
	@echo "🧹 Cleaning up MCP containers, networks, and volumes..."
	docker-compose -f $(MCP_COMPOSE_FILE) -p $(MCP_PROJECT_NAME) down -v --remove-orphans
	docker system prune -f

# Quick MCP deployment (build + start + test)
mcp-deploy: mcp-build mcp-start mcp-test
	@echo "🎉 MCP deployment completed successfully!"

# Show MCP service endpoints
mcp-endpoints:
	@echo "🌐 Service endpoints:"
	@echo "  Service Registry:   http://localhost:8000"
	@echo "  Data Processor:     http://localhost:8001"
	@echo "  RAG Context:        http://localhost:8002"
	@echo "  LLM Summarizer:     http://localhost:8003"
	@echo "  Quality Evaluator:  http://localhost:8004"
	@echo "  API Gateway:        http://localhost:8005"
	@echo "  Weaviate:           http://localhost:8080"
