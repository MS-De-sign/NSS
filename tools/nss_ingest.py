#!/usr/bin/env python3
"""Public NSS entry point; the legacy module name remains import-compatible."""

from neurofs_ingest import main


if __name__ == "__main__":
    raise SystemExit(main())
