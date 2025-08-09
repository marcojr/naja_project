#!/usr/bin/env python3
"""
Validation script for LLM Knowledge Summarizer project.

This script validates all components of the project to ensure
everything is working correctly after setup.
"""

import sys
import importlib
import subprocess
from pathlib import Path
from typing import List, Tuple


def run_command(cmd: List[str]) -> Tuple[bool, str]:
    """Run a command and return success status and output."""
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr


def test_imports() -> bool:
    """Test if all major imports work."""
    imports_to_test = [
        "app.main",
        "protos.knowledge_service_pb2",
        "workflows.config",
        "fastapi",
        "flytekit",
        "torch",
        "transformers",
    ]
    
    print("🔍 Testing imports...")
    all_passed = True
    
    for module in imports_to_test:
        try:
            importlib.import_module(module)
            print(f"  ✅ {module}")
        except ImportError as e:
            print(f"  ❌ {module}: {e}")
            all_passed = False
    
    return all_passed


def test_fastapi() -> bool:
    """Test FastAPI application."""
    print("🚀 Testing FastAPI app...")
    try:
        from app.main import app
        print("  ✅ FastAPI app imports successfully")
        return True
    except Exception as e:
        print(f"  ❌ FastAPI app failed: {e}")
        return False


def test_pytest() -> bool:
    """Test pytest execution."""
    print("🧪 Running tests...")
    success, output = run_command(["poetry", "run", "pytest", "tests/", "-v"])
    if success:
        print("  ✅ All tests passed")
        return True
    else:
        print(f"  ❌ Tests failed: {output}")
        return False


def test_linting() -> bool:
    """Test code formatting."""
    print("🎨 Testing code formatting...")
    
    # Test black
    success, _ = run_command(["poetry", "run", "black", "--check", "app/", "tests/"])
    if success:
        print("  ✅ Black formatting is correct")
    else:
        print("  ⚠️  Black formatting issues (can be fixed with 'poetry run black app/ tests/')")
    
    return True  # Non-blocking for now


def test_project_structure() -> bool:
    """Test project structure."""
    print("📁 Validating project structure...")
    
    required_dirs = [
        "app",
        "protos", 
        "workflows",
        "scripts",
        "tests",
        "data",
        "models",
        "experiments",
        "logs"
    ]
    
    required_files = [
        "pyproject.toml",
        "README.md",
        "docker-compose.yml",
        "docker-compose.flyte.yml",
        "app/main.py",
        "app/__init__.py",
        "tests/test_main.py",
        "protos/knowledge_service.proto"
    ]
    
    all_good = True
    
    for directory in required_dirs:
        if Path(directory).exists():
            print(f"  ✅ {directory}/")
        else:
            print(f"  ❌ Missing directory: {directory}/")
            all_good = False
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"  ✅ {file_path}")
        else:
            print(f"  ❌ Missing file: {file_path}")
            all_good = False
    
    return all_good


def test_docker_compose() -> bool:
    """Test Docker Compose configurations."""
    print("🐳 Testing Docker Compose configurations...")
    
    # Test main docker-compose.yml
    success, _ = run_command(["docker", "compose", "config"])
    if success:
        print("  ✅ docker-compose.yml is valid")
    else:
        print("  ❌ docker-compose.yml has issues")
        return False
    
    # Test Flyte docker-compose.yml
    success, _ = run_command(["docker", "compose", "-f", "docker-compose.flyte.yml", "config"])
    if success:
        print("  ✅ docker-compose.flyte.yml is valid")
    else:
        print("  ❌ docker-compose.flyte.yml has issues")
        return False
    
    return True


def main():
    """Run all validation tests."""
    print("🔍 LLM Knowledge Summarizer - Project Validation")
    print("=" * 50)
    
    tests = [
        ("Project Structure", test_project_structure),
        ("Python Imports", test_imports),
        ("FastAPI Application", test_fastapi),
        ("Unit Tests", test_pytest),
        ("Code Formatting", test_linting),
        ("Docker Compose", test_docker_compose),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}")
        print("-" * len(test_name))
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"  ❌ Unexpected error: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 VALIDATION SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\n🎯 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All validations passed! Project is ready for development.")
        sys.exit(0)
    else:
        print("⚠️  Some validations failed. Please review and fix the issues.")
        sys.exit(1)


if __name__ == "__main__":
    main()
