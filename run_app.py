"""Launch the local dashboard and open its browser view once ready."""
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

HOST = "127.0.0.1"


def choose_port(preferred=8501):
    with socket.socket() as listener:
        try:
            listener.bind((HOST, preferred))
        except OSError:
            listener.bind((HOST, 0))
        return listener.getsockname()[1]


def open_when_ready(url):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            with urlopen(f"{url}/_stcore/health", timeout=0.5):
                break
        except (URLError, TimeoutError):
            time.sleep(0.25)
    else:
        return
    webbrowser.open(url)


def main():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    app = base / "app.py"
    if not app.is_file():
        raise FileNotFoundError(f"Missing dashboard file at {app}")

    from streamlit.web.cli import main as streamlit_main

    port = choose_port()
    url = f"http://{HOST}:{port}"
    print(f"Invicto Twin  {url}", flush=True)
    threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    sys.argv = [
        "streamlit", "run", str(app), f"--server.address={HOST}", f"--server.port={port}",
        "--server.headless=true", "--server.enableStaticServing=true",
        "--browser.gatherUsageStats=false",
    ]
    streamlit_main()


if __name__ == "__main__":
    main()
