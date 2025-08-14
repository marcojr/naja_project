"""
NAJA Dashboard Launcher
======================

Startup script for the executive web dashboard.
Checks dependencies, configures environment and starts the server.
"""

import sys
import subprocess
import importlib
import os
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required. Current version:", sys.version)
        return False
    print(f"✅ Python {sys.version.split()[0]} detected")
    return True

def check_and_install_dependencies():
    """Check and install required dependencies"""
    required_packages = [
        "fastapi",
        "uvicorn[standard]", 
        "jinja2",
        "python-multipart",
        "httpx",
        "python-docx",
        "reportlab",
        "python-pptx",
        "pandas",
        "numpy"
    ]
    
    missing_packages = []
    
    print("\n🔍 Checking dependencies...")
    
    # Check installed packages
    for package in required_packages:
        try:
            # Remove [standard] for import
            import_name = package.split('[')[0].replace('-', '_')
            
            # Special mapping cases
            if import_name == "python_multipart":
                import_name = "multipart"
            elif import_name == "python_docx":
                import_name = "docx"
            elif import_name == "python_pptx":
                import_name = "pptx"
            
            importlib.import_module(import_name)
            print(f"  ✅ {package.split('[')[0]}")
            
        except ImportError:
            missing_packages.append(package)
            print(f"  ❌ {package.split('[')[0]} - not found")
    
    if not missing_packages:
        print("  ✅ All dependencies are installed")
        return True
    
    # Install missing packages
    print(f"\n📦 Installing {len(missing_packages)} missing packages...")
    for package in missing_packages:
        print(f"  📥 Installing {package}...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", package], 
                check=True, 
                capture_output=True, 
                text=True
            )
            print(f"  ✅ {package} installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"  ❌ Failed to install {package}: {e}")
            return False
    
    return True

def setup_environment():
    """Configure environment variables"""
    print("\n⚙️  Configuring environment...")
    
    # Default configurations
    env_vars = {
        "NAJA_API_URL": "http://localhost:8000",
        "NAJA_DASHBOARD_HOST": "127.0.0.1", 
        "NAJA_DASHBOARD_PORT": "8080"
    }
    
    for var, default_value in env_vars.items():
        if var not in os.environ:
            os.environ[var] = default_value
        print(f"  📍 {var} set to {os.environ[var]}")
    
    print("  ✅ Environment configured")

def check_directory_structure():
    """Verify required directory structure"""
    print("\n📁 Checking directory structure...")
    
    required_dirs = [
        "src/web/templates",
        "src/web/static/css", 
        "src/web/static/js",
        "src/web/services"
    ]
    
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✅ {dir_path}")
        else:
            print(f"  ❌ {dir_path} - missing")
            path.mkdir(parents=True, exist_ok=True)
            print(f"  📁 Created {dir_path}")

def start_dashboard():
    """Start the NAJA dashboard server"""
    print("\n🚀 Starting NAJA Dashboard...")
    
    host = os.environ.get("NAJA_DASHBOARD_HOST", "127.0.0.1")
    port = os.environ.get("NAJA_DASHBOARD_PORT", "8080")
    
    print(f"  🌐 Server starting at http://{host}:{port}")
    print(f"  📊 Dashboard available at http://{host}:{port}/")
    print(f"  🔧 API documentation at http://{host}:{port}/docs")
    
    print("\n" + "="*60)
    print("  NAJA Executive Dashboard - Ready to use!")
    print("  Press Ctrl+C to stop the server")
    print("="*60)
    
    try:
        # Add current directory to Python path
        sys.path.insert(0, str(Path.cwd()))
        
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "src.web.dashboard_app:app",
            "--host", host,
            "--port", port,
            "--reload"
        ], check=True)
        
    except KeyboardInterrupt:
        print("\n\n🔒 Server stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error starting server: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False
    
    return True

def main():
    """Main launcher function"""
    print("🧠 NAJA Executive Dashboard - Launcher")
    print("="*50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check and install dependencies
    if not check_and_install_dependencies():
        print("\n❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup environment
    setup_environment()
    
    # Check directory structure
    check_directory_structure()
    
    # Start dashboard
    if not start_dashboard():
        sys.exit(1)

if __name__ == "__main__":
    main()
