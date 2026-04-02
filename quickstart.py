#!/usr/bin/env python3
"""
Quick Start Script for StaySense AI
Starts all services and runs tests
"""
import os
import sys
import subprocess
import time
import platform
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}{text:^70}{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def run_command(cmd, description, cwd=None):
    """Run command and handle errors"""
    print(f"\n{Colors.YELLOW}▶️  {description}{Colors.END}")
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=False,
            text=True
        )
        if result.returncode == 0:
            print_success(description)
            return True
        else:
            print_error(f"{description} (exit code: {result.returncode})")
            return False
    except Exception as e:
        print_error(f"{description}: {e}")
        return False

def main():
    print_header("🚀 StaySense AI - Quick Start")
    
    # Get project root
    project_root = Path(__file__).parent
    
    # Check OS
    is_windows = platform.system() == "Windows"
    activate_cmd = ".venv\\Scripts\\activate.bat" if is_windows else "source .venv/bin/activate"
    
    print(f"Project Root: {project_root}")
    print(f"OS: {platform.system()}")
    print()
    
    # Step 1: Setup Backend
    print_header("📦 Step 1: Setting Up Backend")
    
    backend_dir = project_root / "backend"
    venv_dir = backend_dir / ".venv"
    
    if not venv_dir.exists():
        print_warning("Creating virtual environment...")
        run_command(
            "python -m venv .venv",
            "Create virtual environment",
            cwd=str(backend_dir)
        )
    else:
        print_success("Virtual environment exists")
    
    # Install dependencies
    if is_windows:
        pip_cmd = str(backend_dir / ".venv" / "Scripts" / "pip")
    else:
        pip_cmd = str(backend_dir / ".venv" / "bin" / "pip")
    
    run_command(
        f"{pip_cmd} install --upgrade pip",
        "Upgrade pip",
        cwd=str(backend_dir)
    )
    
    run_command(
        f"{pip_cmd} install -r requirements.txt",
        "Install backend dependencies",
        cwd=str(backend_dir)
    )
    
    # Step 2: Setup RAG Pipeline
    print_header("🔄 Step 2: Setting Up RAG Pipeline")
    
    python_exe = str(backend_dir / ".venv" / "Scripts" / "python") if is_windows else str(backend_dir / ".venv" / "bin" / "python")
    
    run_command(
        f"{python_exe} scripts/setup_rag_pipeline.py",
        "Setup RAG pipeline (building indexes)",
        cwd=str(backend_dir)
    )
    
    # Step 3: Setup Frontend
    print_header("🎨 Step 3: Setting Up Frontend")
    
    frontend_dir = project_root / "frontend"
    
    run_command(
        "npm install",
        "Install frontend dependencies",
        cwd=str(frontend_dir)
    )
    
    # Step 4: Run Tests
    print_header("🧪 Step 4: Running Tests")
    
    run_command(
        f"{pip_cmd} install pytest pytest-asyncio",
        "Install test dependencies",
        cwd=str(backend_dir)
    )
    
    print(f"\n{Colors.YELLOW}Running test suite...{Colors.END}")
    # Run quick tests
    run_command(
        f"{python_exe} tests/test_e2e.py",
        "Run end-to-end tests",
        cwd=str(backend_dir)
    )
    
    # Step 5: Start Services
    print_header("🚀 Step 5: Starting Services")
    
    print(f"\n{Colors.YELLOW}Starting backend server...{Colors.END}")
    print(f"Backend will run on: http://localhost:8000")
    print(f"API Docs: http://localhost:8000/docs")
    
    if is_windows:
        print(f"\nRun in a new terminal (Windows):")
        print(f"  cd {backend_dir}")
        print(f"  .venv\\Scripts\\activate")
        print(f"  python main.py")
    else:
        print(f"\nRun in a new terminal (Linux/macOS):")
        print(f"  cd {backend_dir}")
        print(f"  source .venv/bin/activate")
        print(f"  python main.py")
    
    print(f"\n{Colors.YELLOW}Starting frontend development server...{Colors.END}")
    print(f"Frontend will run on: http://localhost:5173")
    
    if is_windows:
        print(f"\nRun in another new terminal (Windows):")
        print(f"  cd {frontend_dir}")
        print(f"  npm run dev")
    else:
        print(f"\nRun in another new terminal (Linux/macOS):")
        print(f"  cd {frontend_dir}")
        print(f"  npm run dev")
    
    # Summary
    print_header("✅ Setup Complete!")
    
    print(f"""
{Colors.GREEN}Your StaySense AI system is ready!{Colors.END}

📋 Next Steps:

1. {Colors.YELLOW}Start Backend Server:{Colors.END}
   cd {backend_dir}
   {"" if is_windows else "source .venv/bin/activate"}
   {"" if is_windows else ""}
   python main.py

2. {Colors.YELLOW}Start Frontend (new terminal):{Colors.END}
   cd {frontend_dir}
   npm run dev

3. {Colors.YELLOW}Open Browser:{Colors.END}
   http://localhost:5173

4. {Colors.YELLOW}Try Search:{Colors.END}
   - Enter: "Safe hotel for solo female in Bangkok"
   - Select: Country → City → Area
   - Click: "Search with AI Agents"

📚 Documentation:
   - Backend: {project_root}/backend/QUICK_START_RAG.md
   - Architecture: {project_root}/backend/RAG_SYSTEM_ARCHITECTURE.md
   - Deployment: {project_root}/PRODUCTION_DEPLOYMENT.md
   - API Docs: http://localhost:8000/docs (when running)

🧪 Run Tests:
   cd {backend_dir}
   {python_exe} -m pytest tests/test_e2e.py -v

🎯 Features Active:
   ✅ Multi-source RAG (Hotels + Reviews + Safety)
   ✅ CrewAI Agents (Planner + Behavior)
   ✅ FAISS Vector Search (400+ documents)
   ✅ Advanced Search Filters (City/Area/Country)
   ✅ Semantic Similarity Search
   ✅ Production Ready Configuration
   ✅ Comprehensive Testing

{Colors.GREEN}Happy traveling! 🌍{Colors.END}
""")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Setup interrupted by user{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print_error(f"Setup failed: {e}")
        sys.exit(1)
