#!/bin/bash

# MCP Services Docker Deployment Script
# This script provides easy management of the MCP containerized services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.yml"
PROJECT_NAME="naja-mcp"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if Docker is running
check_docker() {
    if ! docker info >/dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker first."
        exit 1
    fi
}

# Function to build all services
build_services() {
    print_status "Building MCP services..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME build --parallel
    print_success "All services built successfully"
}

# Function to start services
start_services() {
    print_status "Starting MCP services..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME up -d
    print_success "All services started"
    
    print_status "Waiting for services to be healthy..."
    sleep 30
    
    # Check health status
    check_health
}

# Function to stop services
stop_services() {
    print_status "Stopping MCP services..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down
    print_success "All services stopped"
}

# Function to restart services
restart_services() {
    print_status "Restarting MCP services..."
    stop_services
    start_services
}

# Function to check service health
check_health() {
    print_status "Checking service health..."
    
    services=("service-registry:8000" "data-processor:8001" "rag-context:8002" "llm-summarizer:8003" "quality-evaluator:8004" "api-gateway:8005")
    
    for service in "${services[@]}"; do
        name=$(echo $service | cut -d':' -f1)
        port=$(echo $service | cut -d':' -f2)
        
        if curl -s -f "http://localhost:$port/health" >/dev/null; then
            print_success "$name is healthy (port $port)"
        else
            print_error "$name is unhealthy (port $port)"
        fi
    done
}

# Function to view logs
view_logs() {
    if [ -z "$1" ]; then
        print_status "Showing logs for all services..."
        docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f
    else
        print_status "Showing logs for $1..."
        docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f "$1"
    fi
}

# Function to show service status
show_status() {
    print_status "Service status:"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps
    
    echo ""
    print_status "Container resource usage:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" $(docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps -q)
}

# Function to run tests against containerized services
run_tests() {
    print_status "Running integration tests against containerized services..."
    
    # Wait for services to be ready
    sleep 10
    
    # Run tests
    python -m pytest mcp/tests/test_mcp_integration.py -v
    
    if [ $? -eq 0 ]; then
        print_success "All tests passed"
    else
        print_error "Some tests failed"
        exit 1
    fi
}

# Function to clean up everything
cleanup() {
    print_warning "This will remove all containers, networks, and volumes"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Cleaning up..."
        docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down -v --remove-orphans
        docker system prune -f
        print_success "Cleanup completed"
    else
        print_status "Cleanup cancelled"
    fi
}

# Function to show help
show_help() {
    echo "MCP Services Docker Management Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  build     Build all service images"
    echo "  start     Start all services"
    echo "  stop      Stop all services"
    echo "  restart   Restart all services"
    echo "  status    Show service status and resource usage"
    echo "  health    Check service health"
    echo "  logs      Show logs for all services"
    echo "  logs [service]  Show logs for specific service"
    echo "  test      Run integration tests"
    echo "  cleanup   Remove all containers, networks, and volumes"
    echo "  help      Show this help message"
    echo ""
    echo "Services:"
    echo "  service-registry (port 8000)"
    echo "  data-processor (port 8001)"
    echo "  rag-context (port 8002)"
    echo "  llm-summarizer (port 8003)"
    echo "  quality-evaluator (port 8004)"
    echo "  api-gateway (port 8005)"
    echo "  weaviate (port 8080)"
}

# Main script logic
check_docker

case "${1:-help}" in
    build)
        build_services
        ;;
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        restart_services
        ;;
    status)
        show_status
        ;;
    health)
        check_health
        ;;
    logs)
        view_logs "$2"
        ;;
    test)
        run_tests
        ;;
    cleanup)
        cleanup
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
