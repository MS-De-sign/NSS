#!/usr/bin/env python3
"""Public NSS MCP entry point; the legacy module remains compatible."""

from neurofs_mcp import main


if __name__ == "__main__":
    raise SystemExit(main())
