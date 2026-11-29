"""Run PantryPath locally. No third-party dependencies."""
import argparse
import sys
import threading
import webbrowser
from server import PantryServer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--demo", action="store_true", help="Use a separate synthetic demonstration database")
    parser.add_argument("--open", action="store_true", help="Open the default browser")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be 1–65535")
    try:
        server = PantryServer(("127.0.0.1", args.port), demo=args.demo)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Cannot start PantryPath: {exc}\nChoose another --port if the address is in use.\n")
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"PantryPath {'SYNTHETIC DEMO' if args.demo else 'SESSION'}: {url}\nEach browser tab has a temporary pantry session.\nPress Ctrl+C to stop.", flush=True)
    if args.open:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
