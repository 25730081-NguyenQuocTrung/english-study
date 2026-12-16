"""Entry point: run English Study as a local web app.

english-study              # http://127.0.0.1:5000
english-study --debug      # auto-reload and error pages while developing
english-study --port 8000
"""

import argparse

from . import create_app


def main() -> None:
    parser = argparse.ArgumentParser(prog="english-study")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true", help="tự reload khi sửa code (dev)")
    args = parser.parse_args()

    app = create_app()
    app.run(host="127.0.0.1", port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
