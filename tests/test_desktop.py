"""Verify the desktop-owned server is isolated and can be shut down as a group."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import unittest
from urllib.request import urlopen
from tempfile import TemporaryFile

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / 'scripts/desktop_server.py'


class DesktopTests(unittest.TestCase):
    def test_invalid_port_is_rejected(self):
        for port in ['bad', '80', '99999']:
            result = subprocess.run([sys.executable, str(SERVER), port], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'local server port', result.stderr)

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS desktop server')
    def test_server_health_and_owned_process_group_shutdown(self):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
        url = f'http://127.0.0.1:{port}/_stcore/health'
        with TemporaryFile() as log:
            process = subprocess.Popen([sys.executable, str(SERVER), str(port)], cwd=ROOT, stdout=log, stderr=log)
            try:
                ready = False
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and process.poll() is None:
                    try:
                        with urlopen(url, timeout=0.5) as response:
                            ready = response.read() == b'ok'
                        if ready: break
                    except OSError: pass
                    time.sleep(0.1)
                if not ready:
                    log.seek(0); self.fail(log.read().decode(errors='replace'))
                self.assertEqual(os.getpgid(process.pid), process.pid)
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=10)
                with self.assertRaises(OSError): urlopen(url, timeout=1)
            finally:
                if process.poll() is None:
                    if os.getpgid(process.pid) == process.pid: os.killpg(process.pid, signal.SIGTERM)
                    else: process.terminate()
                    process.wait(timeout=10)


if __name__ == '__main__': unittest.main()
