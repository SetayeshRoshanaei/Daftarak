"""Check real SQLite persistence across independent Python processes.

Usage: python qa/persistence_probe.py
The probe uses a temporary copy and database, NEVER touching the user's db.sqlite3.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANAGE = "manage.py"


def run(cwd, args):
    p = subprocess.run([sys.executable, MANAGE, *args], cwd=cwd,
                       text=True, capture_output=True, env=os.environ.copy())
    if p.returncode:
        raise RuntimeError(f"Command failed: {args}\n{p.stdout}\n{p.stderr}")
    return p.stdout.strip()


def main():
    with tempfile.TemporaryDirectory(prefix="daftarak_persistence_") as d:
        temp = Path(d)
        shutil.copytree(ROOT / "Todolist", temp / "Todolist",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        shutil.copytree(ROOT / "ToDo", temp / "ToDo",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy2(ROOT / MANAGE, temp / MANAGE)
        run(temp, ["migrate", "--noinput", "--verbosity", "0"])
        first = run(temp, ["shell", "-c", "from Todolist.models import Todo; "
                            "t=Todo.objects.create(title='Persistence check', description='saved'); "
                            "print('INSERTED',t.pk,t.status)"])
        second = run(temp, ["shell", "-c", "from Todolist.models import Todo; "
                             "t=Todo.objects.get(title='Persistence check'); "
                             "assert t.description=='saved' and t.status=='pending'; "
                             "t.description='edited'; t.status='done'; t.save(); "
                             "print('EDITED_AND_TOGGLED',t.pk,t.status)"])
        third = run(temp, ["shell", "-c", "from Todolist.models import Todo; "
                            "t=Todo.objects.get(title='Persistence check'); "
                            "assert t.description=='edited' and t.status=='done'; "
                            "print('READ_AFTER_NEW_PROCESS',t.pk,t.description,t.status)"])
        fourth = run(temp, ["shell", "-c", "from Todolist.models import Todo; "
                             "Todo.objects.get(title='Persistence check').delete(); "
                             "print('DELETED')"])
        fifth = run(temp, ["shell", "-c", "from Todolist.models import Todo; "
                            "assert not Todo.objects.filter(title='Persistence check').exists(); "
                            "print('DELETE_CONFIRMED_IN_NEW_PROCESS')"])
        for entry in (first, second, third, fourth, fifth):
            print(entry.splitlines()[-1])
    print("PERSISTENCE_PROBE: PASS (5 independent processes, isolated SQLite DB)")


if __name__ == "__main__":
    main()
