"""Gita Guidance: offline Bhagavad Gita guidance.

Start with:  ./uvw run gita-guidance            then open http://127.0.0.1:8000 in your browser
Options:     --port 8080  --host 0.0.0.0  --open (try to open a browser window automatically)
"""


def _open_quietly(url: str) -> None:
    """Launch the default browser detached, with its output silenced so a browser crash or
    warnings never mix into (or take down) the server's terminal."""
    import os
    import shutil
    import subprocess
    import webbrowser

    opener = shutil.which("xdg-open") or shutil.which("open")
    if opener:
        subprocess.Popen([opener, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, start_new_session=True,
                         env={k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"})
    else:
        webbrowser.open(url)


def main() -> None:
    import argparse
    import threading

    import uvicorn

    p = argparse.ArgumentParser(prog="gita-guidance", description="Run Gita Guidance locally.")
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to reach it from other devices on your network")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--open", action="store_true", help="try to open a browser window automatically")
    p.add_argument("--no-browser", action="store_true", help=argparse.SUPPRESS)  # kept for old habits
    args = p.parse_args()

    import socket
    with socket.socket() as s:
        try:
            s.bind((args.host, args.port))
        except OSError:
            raise SystemExit(
                f"\n  Port {args.port} is already in use. Gita Guidance may already be running:"
                f" try opening http://127.0.0.1:{args.port}\n"
                f"  Or start it on another port:  ./uvw run gita-guidance --port {args.port + 1}\n")

    url = f"http://{'127.0.0.1' if args.host == '0.0.0.0' else args.host}:{args.port}"
    if args.open and not args.no_browser:
        threading.Timer(2.5, _open_quietly, args=(url,)).start()
    print(f"\n  Gita Guidance is running.\n  Open {url} in your browser.\n  Press Ctrl+C to stop.\n")
    uvicorn.run("gita_guidance.api.app:app", host=args.host, port=args.port, log_level="warning")
