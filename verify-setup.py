#!/usr/bin/env python3
"""
StaySense AI - System Verification Script
Checks all components are properly set up and ready to run
"""

import os
import sys
import json
from pathlib import Path

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def check_file(path, name):
    """Check if a file exists"""
    if Path(path).exists():
        print(f"  {Colors.GREEN}✓{Colors.END} {name}")
        return True
    else:
        print(f"  {Colors.RED}✗{Colors.END} {name} - NOT FOUND: {path}")
        return False

def check_dir(path, name):
    """Check if a directory exists"""
    if Path(path).exists() and Path(path).is_dir():
        print(f"  {Colors.GREEN}✓{Colors.END} {name}")
        return True
    else:
        print(f"  {Colors.RED}✗{Colors.END} {name} - NOT FOUND: {path}")
        return False

def main():
    print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}  StaySense AI - System Verification{Colors.END}")
    print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
    
    project_root = Path(__file__).parent
    all_ok = True
    
    # ==================== Backend Structure ====================
    print(f"{Colors.YELLOW}Backend Structure:{Colors.END}")
    backend_checks = [
        (f"{project_root}/backend/main.py", "Backend entry point"),
        (f"{project_root}/backend/app/main.py", "FastAPI app"),
        (f"{project_root}/backend/requirements.txt", "Dependencies"),
        (f"{project_root}/backend/app/agents/travel_crew.py", "Travel agents"),
        (f"{project_root}/backend/app/services/gemini_service.py", "Gemini service"),
        (f"{project_root}/backend/app/services/dynamic_data_loader.py", "Data loader"),
        (f"{project_root}/backend/app/api/v1/router.py", "API router"),
    ]
    for path, name in backend_checks:
        if not check_file(path, name):
            all_ok = False
    
    # ==================== Data Files ====================
    print(f"\n{Colors.YELLOW}Data Files:{Colors.END}")
    data_checks = [
        (f"{project_root}/backend/data/raw/hotels.csv", "Hotels data"),
        (f"{project_root}/backend/data/raw/reviews.csv", "Reviews data"),
        (f"{project_root}/backend/data/raw/safety.csv", "Safety data"),
        (f"{project_root}/backend/data/processed/normalized_data.csv", "Processed data"),
        (f"{project_root}/backend/data/processed/embeddings.npy", "Embeddings"),
    ]
    for path, name in data_checks:
        if not check_file(path, name):
            all_ok = False
    
    # ==================== FAISS Index ====================
    print(f"\n{Colors.YELLOW}Vector Index:{Colors.END}")
    if check_dir(f"{project_root}/backend/data/processed/faiss_index", "FAISS index directory"):
        index_file = f"{project_root}/backend/data/processed/faiss_index/index.bin"
        check_file(index_file, "FAISS index file")
    else:
        all_ok = False
    
    # ==================== Frontend Structure ====================
    print(f"\n{Colors.YELLOW}Frontend Structure:{Colors.END}")
    frontend_checks = [
        (f"{project_root}/frontend/package.json", "Package config"),
        (f"{project_root}/frontend/vite.config.js", "Vite config"),
        (f"{project_root}/frontend/src/App.jsx", "Main App component"),
        (f"{project_root}/frontend/src/components/AdvancedSearch.jsx", "Search component"),
    ]
    for path, name in frontend_checks:
        if not check_file(path, name):
            all_ok = False
    
    # ==================== Configuration ====================
    print(f"\n{Colors.YELLOW}Configuration:{Colors.END}")
    env_file = f"{project_root}/.env"
    if check_file(env_file, ".env file"):
        try:
            with open(env_file, 'r') as f:
                content = f.read()
                if 'GEMINI_API_KEY' in content:
                    print(f"  {Colors.GREEN}✓{Colors.END} Gemini API key configured")
                else:
                    print(f"  {Colors.YELLOW}⚠{Colors.END} Gemini API key not found (optional)")
        except:
            pass
    
    check_file(f"{project_root}/.env.template", ".env template")
    
    # ==================== Documentation ====================
    print(f"\n{Colors.YELLOW}Documentation:{Colors.END}")
    doc_checks = [
        (f"{project_root}/backend/QUICK_START_RAG.md", "Quick start guide"),
        (f"{project_root}/backend/RAG_SYSTEM_ARCHITECTURE.md", "Architecture guide"),
        (f"{project_root}/PRODUCTION_DEPLOYMENT.md", "Deployment guide"),
        (f"{project_root}/README.md", "README"),
    ]
    for path, name in doc_checks:
        check_file(path, name)
    
    # ==================== Summary ====================
    print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
    if all_ok:
        print(f"{Colors.GREEN}✓ All critical components verified!{Colors.END}")
        print(f"\n{Colors.YELLOW}Next Steps:{Colors.END}")
        print(f"  1. Review .env file and set your Google/Gemini API keys")
        print(f"  2. Run: python backend/main.py")
        print(f"  3. In another terminal: cd frontend && npm run dev")
        print(f"  4. Open http://localhost:5173 in your browser")
        print()
        return 0
    else:
        print(f"{Colors.RED}✗ Some components are missing!{Colors.END}")
        print(f"\n{Colors.YELLOW}Please check the errors above and run:{Colors.END}")
        print(f"  python quickstart.py")
        print()
        return 1

if __name__ == "__main__":
    sys.exit(main())
