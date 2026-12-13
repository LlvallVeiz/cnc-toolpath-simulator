"""Allow ``python -m cnc_toolpath``."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
