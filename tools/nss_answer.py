#!/usr/bin/env python3
"""Public NSS answer entry point; the legacy module remains compatible."""

from neurofs_answer import main


if __name__ == "__main__":
    raise SystemExit(main())
