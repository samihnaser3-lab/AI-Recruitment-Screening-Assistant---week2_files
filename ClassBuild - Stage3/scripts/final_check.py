import subprocess
import sys
from pathlib import Path

checks = {name: Path(name).exists() for name in ["README.md", "requirements.txt", ".env.example"]}
checks[".env is ignored"] = ".env" in Path(".gitignore").read_text()
for script in ["test_rag.py", "test_app.py", "scripts/run_evaluation.py"]:
    checks[script] = subprocess.run([sys.executable, script]).returncode == 0

for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
sys.exit(not all(checks.values()))
