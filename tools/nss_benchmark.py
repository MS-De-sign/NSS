#!/usr/bin/env python3
"""Public NSS benchmark entry point; the legacy module remains compatible."""

from neurofs_benchmark import main


if __name__ == "__main__":
    raise SystemExit(main())
