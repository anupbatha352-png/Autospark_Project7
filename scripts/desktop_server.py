"""Own a process group so the desktop app can stop only its own server/JVM."""
import os
from pathlib import Path
import sys

if __name__ == '__main__':
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 1024 <= int(sys.argv[1]) <= 65535:
        raise SystemExit('A local server port is required.')
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    try:
        os.setsid()
    except PermissionError:
        if os.getpgrp() != os.getpid():
            raise
    os.execv('/bin/zsh', ['zsh', str(root / 'scripts/run_app.sh'), '--server.port', sys.argv[1]])
