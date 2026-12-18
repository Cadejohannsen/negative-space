#!/usr/bin/env python3
"""
MarketMag Launcher
Starts both backend and frontend servers with a single click.
"""
import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def print_colored(text, color='white'):
    """Print colored text to console."""
    colors = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'cyan': '\033[96m',
        'white': '\033[97m',
        'reset': '\033[0m'
    }
    print(f"{colors.get(color, colors['white'])}{text}{colors['reset']}")

def main():
    # Get script directory
    script_dir = Path(__file__).parent
    backend_dir = script_dir / "backend"
    frontend_dir = script_dir / "frontend"

    print_colored("=" * 50, 'cyan')
    print_colored("MarketMag Launcher", 'green')
    print_colored("=" * 50, 'cyan')
    print()

    # Check if directories exist
    if not backend_dir.exists():
        print_colored(f"Error: Backend directory not found: {backend_dir}", 'red')
        sys.exit(1)
    if not frontend_dir.exists():
        print_colored(f"Error: Frontend directory not found: {frontend_dir}", 'red')
        sys.exit(1)

    # Check for virtual environment
    venv_dir = backend_dir / "venv"
    if not venv_dir.exists():
        print_colored("Virtual environment not found. Creating one...", 'yellow')
        subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)
        print_colored("Virtual environment created.", 'green')

    # Start Backend
    print_colored("Starting Backend Server...", 'cyan')
    backend_script = backend_dir / "venv" / "Scripts" / "python.exe" if os.name == 'nt' else backend_dir / "venv" / "bin" / "python"
    backend_cmd = [str(backend_script), "-m", "app.main"]

    if os.name == 'nt':  # Windows
        backend_process = subprocess.Popen(
            backend_cmd,
            cwd=str(backend_dir),
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            shell=False
        )
    else:  # Unix-like
        backend_process = subprocess.Popen(
            backend_cmd,
            cwd=str(backend_dir),
            shell=False
        )

    print_colored("Backend started (PID: {})".format(backend_process.pid), 'green')

    # Wait for backend to initialize
    print_colored("Waiting for backend to initialize...", 'yellow')
    time.sleep(5)

    # Start Frontend
    print_colored("Starting Frontend Server...", 'cyan')
    frontend_cmd = ["npm", "run", "dev"]

    if os.name == 'nt':  # Windows
        frontend_process = subprocess.Popen(
            frontend_cmd,
            cwd=str(frontend_dir),
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            shell=False
        )
    else:  # Unix-like
        frontend_process = subprocess.Popen(
            frontend_cmd,
            cwd=str(frontend_dir),
            shell=False
        )

    print_colored("Frontend started (PID: {})".format(frontend_process.pid), 'green')

    # Wait for frontend to initialize
    print_colored("Waiting for frontend to initialize...", 'yellow')
    time.sleep(5)

    # Open browser
    print_colored("Opening browser...", 'cyan')
    webbrowser.open("http://localhost:5173")

    print()
    print_colored("=" * 50, 'cyan')
    print_colored("MarketMag is running!", 'green')
    print_colored("=" * 50, 'cyan')
    print_colored("Backend:  http://localhost:8000", 'white')
    print_colored("Frontend: http://localhost:5173", 'white')
    print()
    print_colored("Press Ctrl+C to stop all servers", 'yellow')
    print()

    try:
        # Keep script running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        print_colored("Stopping servers...", 'yellow')
        backend_process.terminate()
        frontend_process.terminate()
        backend_process.wait()
        frontend_process.wait()
        print_colored("Servers stopped.", 'green')
        sys.exit(0)

if __name__ == "__main__":
    main()
