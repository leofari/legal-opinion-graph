"""Start or reopen the local workbench on macOS."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent.parent
WORKBENCH = f"legal-ir:{ROOT}"
OPENER = build_opener(ProxyHandler({}))


def is_workbench(url):
    try:
        with OPENER.open(url + "api/health", timeout=0.5) as response:
            return json.load(response).get("instance") == WORKBENCH
    except (URLError, OSError, ValueError, AttributeError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--fragment", default="")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535.")
    url = f"http://127.0.0.1:{args.port}/"
    if not is_workbench(url):
        data_dir = ROOT / ".local-data"
        data_dir.mkdir(mode=0o700, exist_ok=True)
        log = data_dir / "server.log"
        with log.open("ab") as stream:
            process = subprocess.Popen(
                [sys.executable, str(ROOT / "src/app.py"), "--port", str(args.port)],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
                start_new_session=True,
            )
        for _ in range(40):
            if is_workbench(url):
                break
            if process.poll() is not None:
                parser.exit(1, f"The workbench did not start on port {args.port}. See {log}.\n")
            time.sleep(0.15)
        else:
            parser.exit(1, f"The workbench did not respond at {url}. See {log}.\n")
    print(url + args.fragment)
    if not args.no_browser:
        subprocess.run(["/usr/bin/open", url + args.fragment], check=True)


if __name__ == "__main__":
    main()
