# MCP Services Docker Deployment Script (PowerShell)
# This script provides easy management of the MCP containerized services

param(
    [string]$Command = "help",
    [string]$Service = ""
)

# Configuration
$ComposeFile = "docker-compose.yml"
$ProjectName = "naja-mcp"

# Function to print colored output
function Write-Status {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# Function to check if Docker is running
function Test-Docker {
    try {
        docker info | Out-Null
        return $true
    }
    catch {
        Write-Error "Docker is not running. Please start Docker first."
        exit 1
    }
}

# Function to build all services
function Build-Services {
    Write-Status "Building MCP services..."
    docker-compose -f $ComposeFile -p $ProjectName build --parallel
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services built successfully"
    }
    else {
        Write-Error "Build failed"
        exit 1
    }
}

# Function to start services
function Start-Services {
    Write-Status "Starting MCP services..."
    docker-compose -f $ComposeFile -p $ProjectName up -d
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services started"
        
        Write-Status "Waiting for services to be healthy..."
        Start-Sleep -Seconds 30
        
        # Check health status
        Test-Health
    }
    else {
        Write-Error "Failed to start services"
        exit 1
    }
}

# Function to stop services
function Stop-Services {
    Write-Status "Stopping MCP services..."
    docker-compose -f $ComposeFile -p $ProjectName down
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services stopped"
    }
    else {
        Write-Error "Failed to stop services"
    }
}

# Function to restart services
function Restart-Services {
    Write-Status "Restarting MCP services..."
    Stop-Services
    Start-Services
}

# Function to check service health
function Test-Health {
    Write-Status "Checking service health..."
    
    $services = @(
        @{Name="service-registry"; Port=8000},
        @{Name="data-processor"; Port=8001},
        @{Name="rag-context"; Port=8002},
        @{Name="llm-summarizer"; Port=8003},
        @{Name="quality-evaluator"; Port=8004},
        @{Name="api-gateway"; Port=8005}
    )
    
    foreach ($service in $services) {
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)/health" -Method GET -TimeoutSec 5
            if ($response.StatusCode -eq 200) {
                Write-Success "$($service.Name) is healthy (port $($service.Port))"
            }
            else {
                Write-Error "$($service.Name) is unhealthy (port $($service.Port))"
            }
        }
        catch {
            Write-Error "$($service.Name) is unreachable (port $($service.Port))"
        }
    }
}

# Function to view logs
function Show-Logs {
    param([string]$ServiceName)
    
    if ([string]::IsNullOrEmpty($ServiceName)) {
        Write-Status "Showing logs for all services..."
        docker-compose -f $ComposeFile -p $ProjectName logs -f
    }
    else {
        Write-Status "Showing logs for $ServiceName..."
        docker-compose -f $ComposeFile -p $ProjectName logs -f $ServiceName
    }
}

# Function to show service status
function Show-Status {
    Write-Status "Service status:"
    docker-compose -f $ComposeFile -p $ProjectName ps
    
    Write-Host ""
    Write-Status "Container resource usage:"
    $containers = docker-compose -f $ComposeFile -p $ProjectName ps -q
    if ($containers) {
        docker stats --no-stream --format "table {{.Container}}`t{{.CPUPerc}}`t{{.MemUsage}}`t{{.NetIO}}" $containers
    }
}

# Function to run tests against containerized services
function Invoke-Tests {
    Write-Status "Running integration tests against containerized services..."
    
    # Wait for services to be ready
    Start-Sleep -Seconds 10
    
    # Run tests
    python -m pytest mcp/tests/test_mcp_integration.py -v
    
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All tests passed"
    }
    else {
        Write-Error "Some tests failed"
        exit 1
    }
}

# Function to clean up everything
function Invoke-Cleanup {
    Write-Warning "This will remove all containers, networks, and volumes"
    $confirmation = Read-Host "Are you sure? (y/N)"
    
    if ($confirmation -eq 'y' -or $confirmation -eq 'Y') {
        Write-Status "Cleaning up..."
        docker-compose -f $ComposeFile -p $ProjectName down -v --remove-orphans
        docker system prune -f
        Write-Success "Cleanup completed"
    }
    else {
        Write-Status "Cleanup cancelled"
    }
}

# Function to show help
function Show-Help {
    Write-Host "MCP Services Docker Management Script (PowerShell)" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\docker-deploy.ps1 -Command [COMMAND] [-Service SERVICE]" -ForegroundColor White
    Write-Host ""
    Write-Host "Commands:" -ForegroundColor White
    Write-Host "  build     Build all service images"
    Write-Host "  start     Start all services"
    Write-Host "  stop      Stop all services"
    Write-Host "  restart   Restart all services"
    Write-Host "  status    Show service status and resource usage"
    Write-Host "  health    Check service health"
    Write-Host "  logs      Show logs for all services"
    Write-Host "  test      Run integration tests"
    Write-Host "  cleanup   Remove all containers, networks, and volumes"
    Write-Host "  help      Show this help message"
    Write-Host ""
    Write-Host "Services:" -ForegroundColor White
    Write-Host "  service-registry (port 8000)"
    Write-Host "  data-processor (port 8001)"
    Write-Host "  rag-context (port 8002)"
    Write-Host "  llm-summarizer (port 8003)"
    Write-Host "  quality-evaluator (port 8004)"
    Write-Host "  api-gateway (port 8005)"
    Write-Host "  weaviate (port 8080)"
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Yellow
    Write-Host "  .\docker-deploy.ps1 -Command start"
    Write-Host "  .\docker-deploy.ps1 -Command logs -Service api-gateway"
    Write-Host "  .\docker-deploy.ps1 -Command health"
}

# Main script logic
Test-Docker

switch ($Command.ToLower()) {
    "build" {
        Build-Services
    }
    "start" {
        Start-Services
    }
    "stop" {
        Stop-Services
    }
    "restart" {
        Restart-Services
    }
    "status" {
        Show-Status
    }
    "health" {
        Test-Health
    }
    "logs" {
        Show-Logs -ServiceName $Service
    }
    "test" {
        Invoke-Tests
    }
    "cleanup" {
        Invoke-Cleanup
    }
    "help" {
        Show-Help
    }
    default {
        Write-Error "Unknown command: $Command"
        Write-Host ""
        Show-Help
        exit 1
    }
}
