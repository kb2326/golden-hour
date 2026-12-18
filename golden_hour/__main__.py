"""One command to start: python -m golden_hour [--offline] [--port 8017]

--offline uses fixed rules instead of AI, for when the wifi or the AI credit fails. The page says so on every screen.
"""
import argparse
import os

import uvicorn


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m golden_hour", description="Start Golden Hour.")
    p.add_argument("--offline", action="store_true", help="scripted answers instead of AI, clearly labelled")
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 inside a container")
    p.add_argument("--port", type=int, default=8017)
    args = p.parse_args(argv)
    if args.offline:
        os.environ["GOLDEN_HOUR_OFFLINE"] = "1"
    print(f"Golden Hour on http://{args.host}:{args.port}  health: /health" + ("  (OFFLINE DEMO: no AI)" if args.offline else ""))
    uvicorn.run("golden_hour.web.app:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
