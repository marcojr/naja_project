"""
NAJA Phase 5.3: Test Weaviate Connection and Setup
==============================================

Simple test to check Weaviate availability and setup embedded instance if needed.
"""

import logging
import subprocess
import time
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_weaviate_server():
    """Check if Weaviate server is running on localhost:8080"""
    try:
        import requests
        response = requests.get("http://localhost:8080/v1/meta", timeout=5)
        if response.status_code == 200:
            logger.info("✅ Weaviate server is running on localhost:8080")
            return True
        else:
            logger.info("❌ Weaviate server not responding correctly")
            return False
    except Exception as e:
        logger.info(f"❌ Weaviate server not available: {e}")
        return False


def start_weaviate_docker():
    """Start Weaviate using Docker Compose"""
    try:
        logger.info("🐳 Starting Weaviate with Docker...")
        
        # Create docker-compose.yml for Weaviate
        docker_compose_content = """version: '3.4'
services:
  weaviate:
    command:
    - --host
    - 0.0.0.0
    - --port
    - '8080'
    - --scheme
    - http
    image: cr.weaviate.io/semitechnologies/weaviate:1.25.0
    ports:
    - 8080:8080
    - 50051:50051
    restart: on-failure:0
    environment:
      QUERY_DEFAULTS_LIMIT: 25
      AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED: 'true'
      PERSISTENCE_DATA_PATH: '/var/lib/weaviate'
      DEFAULT_VECTORIZER_MODULE: 'none'
      ENABLE_MODULES: ''
      CLUSTER_HOSTNAME: 'node1'
    volumes:
    - weaviate_data:/var/lib/weaviate
volumes:
  weaviate_data:
"""
        
        # Write docker-compose.yml
        with open("docker-compose.yml", "w") as f:
            f.write(docker_compose_content)
        
        # Start with docker-compose
        result = subprocess.run(
            ["docker-compose", "up", "-d"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            logger.info("✅ Docker Compose started successfully")
            logger.info("⏳ Waiting for Weaviate to be ready...")
            
            # Wait for Weaviate to be ready
            for i in range(30):  # Wait up to 30 seconds
                if check_weaviate_server():
                    return True
                time.sleep(1)
                logger.info(f"⏳ Waiting... ({i+1}/30)")
            
            logger.error("❌ Weaviate didn't start within 30 seconds")
            return False
        else:
            logger.error(f"❌ Docker Compose failed: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Failed to start Weaviate with Docker: {e}")
        return False


def test_weaviate_python_client():
    """Test basic Weaviate Python client functionality"""
    try:
        import weaviate
        
        # Try to connect
        client = weaviate.Client("http://localhost:8080")
        
        # Test basic functionality
        schema = client.schema.get()
        logger.info("✅ Weaviate Python client working")
        logger.info(f"📋 Current classes in schema: {len(schema.get('classes', []))}")
        
        client.close() if hasattr(client, 'close') else None
        return True
        
    except Exception as e:
        logger.error(f"❌ Weaviate Python client test failed: {e}")
        return False


def main():
    """Main function to test Weaviate setup"""
    logger.info("🚀 NAJA Phase 5.3: Weaviate Setup Test")
    logger.info("=" * 50)
    
    # Step 1: Check if Weaviate is already running
    if check_weaviate_server():
        logger.info("✅ Weaviate server is already running")
    else:
        logger.info("🔧 Weaviate server not running, attempting to start...")
        
        # Step 2: Try to start with Docker
        if not start_weaviate_docker():
            logger.error("❌ Failed to start Weaviate server")
            logger.info("💡 Please ensure Docker is installed and running")
            logger.info("💡 Or start Weaviate manually: docker run -p 8080:8080 cr.weaviate.io/semitechnologies/weaviate:1.25.0")
            return False
    
    # Step 3: Test Python client
    if test_weaviate_python_client():
        logger.info("🎉 Weaviate setup successful!")
        logger.info("✅ Ready for Phase 5.3 indexing")
        return True
    else:
        logger.error("❌ Weaviate setup failed")
        return False


if __name__ == "__main__":
    main()
