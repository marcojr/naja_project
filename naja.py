#!/usr/bin/env python3
"""
NAJA LLM Knowledge Summarizer - Main Entry Point
==============================================

Professional entry point for the NAJA system.
Usage:
    python naja.py --api                   # Start FastAPI server
    python naja.py --test                  # Run comprehensive tests
    python naja.py --summarize <file>      # Process single file
    python naja.py --batch <directory>     # Process batch files
"""

import sys
import argparse
from pathlib import Path

# Add src to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

def main():
    parser = argparse.ArgumentParser(
        description="NAJA LLM Knowledge Summarizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument("--api", action="store_true", 
                       help="Start FastAPI server")
    parser.add_argument("--test", action="store_true",
                       help="Run comprehensive test suite")
    parser.add_argument("--summarize", type=str,
                       help="Process single file")
    parser.add_argument("--batch", type=str,
                       help="Process batch directory")
    parser.add_argument("--port", type=int, default=8000,
                       help="API server port (default: 8000)")
    parser.add_argument("--host", type=str, default="127.0.0.1",
                       help="API server host (default: 127.0.0.1)")
    
    args = parser.parse_args()
    
    if args.api:
        print("🚀 Starting NAJA FastAPI Server...")
        try:
            import uvicorn
            from src.api.fastapi_integration import app
            uvicorn.run(app, host=args.host, port=args.port)
        except ImportError as e:
            print(f"❌ Error: {e}")
            print("💡 Install: pip install fastapi uvicorn")
            sys.exit(1)
    
    elif args.test:
        print("🧪 Running NAJA Comprehensive Tests...")
        import subprocess
        result = subprocess.run([sys.executable, "tests/comprehensive_test.py"])
        sys.exit(result.returncode)
    
    elif args.summarize:
        print(f"📝 Processing file: {args.summarize}")
        # TODO: Implement single file processing
        print("⚠️ Single file processing not yet implemented")
        
    elif args.batch:
        print(f"📂 Processing batch: {args.batch}")  
        # TODO: Implement batch processing
        print("⚠️ Batch processing not yet implemented")
        
    else:
        parser.print_help()
        print("\n🎯 Quick Start:")
        print("   python naja.py --test     # Validate system")
        print("   python naja.py --api      # Start API server")

if __name__ == "__main__":
    main()
