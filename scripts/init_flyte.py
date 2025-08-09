"""
Flyte Project Initialization Script

This script sets up a local Flyte development environment
for the LLM Knowledge Summarizer project.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(command: str, cwd: str = None) -> tuple[int, str, str]:
    """
    Run a shell command and return the result.
    
    Args:
        command: Command to execute
        cwd: Working directory for the command
        
    Returns:
        Tuple of (return_code, stdout, stderr)
    """
    print(f"Running: {command}")
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        cwd=cwd
    )
    
    if result.stdout:
        print(f"STDOUT: {result.stdout}")
    if result.stderr:
        print(f"STDERR: {result.stderr}")
        
    return result.returncode, result.stdout, result.stderr


def check_prerequisites():
    """Check if required tools are installed."""
    print("Checking prerequisites...")
    
    # Check Docker
    code, _, _ = run_command("docker --version")
    if code != 0:
        print("❌ Docker is not installed or not running")
        return False
    print("✅ Docker is available")
    
    # Check Docker Compose
    code, _, _ = run_command("docker compose version")
    if code != 0:
        print("❌ Docker Compose is not available")
        return False
    print("✅ Docker Compose is available")
    
    # Check Poetry
    code, _, _ = run_command("poetry --version")
    if code != 0:
        print("❌ Poetry is not installed")
        return False
    print("✅ Poetry is available")
    
    return True


def create_flyte_config():
    """Create Flyte configuration files."""
    print("Creating Flyte configuration...")
    
    # Create flyte.yaml config file
    flyte_config = """
admin:
  endpoint: localhost:30081
  insecure: true

logger:
  show-source: true
  level: 6

storage:
  type: minio
  connection:
    access-key: minio
    auth-type: accesskey
    secret-key: miniostorage
    disable-ssl: true
    endpoint: http://localhost:9000
    region: us-east-1

tasks:
  task-plugins:
    enabled-plugins:
      - container
      - sidecar
      - k8s-array
    default-for-task-types:
      container: container
      sidecar: sidecar
      container_array: k8s-array

cluster:
  endpoint: localhost:30081
  insecure: true
"""
    
    with open("flyte.yaml", "w") as f:
        f.write(flyte_config)
    print("✅ Created flyte.yaml")


def create_docker_compose():
    """Create Docker Compose file for local Flyte."""
    print("Creating Docker Compose for Flyte...")
    
    docker_compose = """
version: '3.8'

services:
  # Flyte Sandbox - includes all Flyte components
  flyte-sandbox:
    image: cr.flyte.org/flyteorg/flyte-sandbox:latest
    ports:
      - "30081:30081"  # Flyte Admin API and Console
      - "30082:30082"  # Flyte Propeller
      - "30084:30084"  # Flyte DataCatalog
    environment:
      - FLYTE_DEV=true
      - FLYTE_TEST=true
    volumes:
      - flyte_data:/var/lib/flyte
      - ./workflows:/root/workflows
    networks:
      - flyte-network

  # MinIO for object storage
  minio:
    image: minio/minio:latest
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      - MINIO_ROOT_USER=minio
      - MINIO_ROOT_PASSWORD=miniostorage
    command: server /data --console-address ":9001"
    volumes:
      - minio_data:/data
    networks:
      - flyte-network

volumes:
  flyte_data:
  minio_data:

networks:
  flyte-network:
    driver: bridge
"""
    
    with open("docker-compose.flyte.yml", "w") as f:
        f.write(docker_compose)
    print("✅ Created docker-compose.flyte.yml")


def start_flyte_services():
    """Start Flyte services using Docker Compose."""
    print("Starting Flyte services...")
    
    code, _, _ = run_command("docker compose -f docker-compose.flyte.yml up -d")
    if code != 0:
        print("❌ Failed to start Flyte services")
        return False
    
    print("✅ Flyte services started successfully")
    print("🌐 Flyte Console available at: http://localhost:30081/console")
    print("📊 MinIO Console available at: http://localhost:9001")
    print("   Username: minio")
    print("   Password: miniostorage")
    
    return True


def setup_flyte_project():
    """Initialize Flyte project structure."""
    print("Setting up Flyte project...")
    
    # Create necessary directories
    os.makedirs("workflows", exist_ok=True)
    os.makedirs("scripts", exist_ok=True)
    
    # Initialize Flyte project
    code, _, _ = run_command("pyflyte init flytesnacks")
    if code != 0:
        print("⚠️  Flyte init failed, continuing with manual setup...")
    
    print("✅ Flyte project setup complete")


def main():
    """Main initialization function."""
    print("🚀 Initializing Flyte environment for LLM Knowledge Summarizer")
    print("=" * 60)
    
    if not check_prerequisites():
        print("❌ Prerequisites check failed. Please install missing tools.")
        sys.exit(1)
    
    create_flyte_config()
    create_docker_compose()
    
    # Ask user if they want to start services
    response = input("Do you want to start Flyte services now? (y/n): ").lower()
    if response in ['y', 'yes']:
        if start_flyte_services():
            setup_flyte_project()
            print("\n🎉 Flyte environment initialized successfully!")
            print("\nNext steps:")
            print("1. Wait a few minutes for services to fully start")
            print("2. Visit http://localhost:30081/console to access Flyte UI")
            print("3. Run 'pyflyte run workflows/summarization_workflow.py document_summarization_workflow --content_list '[\"Test content\"]'")
        else:
            print("❌ Failed to start Flyte services")
            sys.exit(1)
    else:
        print("✅ Configuration files created. Run the following to start services:")
        print("docker compose -f docker-compose.flyte.yml up -d")


if __name__ == "__main__":
    main()
