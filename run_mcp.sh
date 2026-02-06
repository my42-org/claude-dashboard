#!/bin/bash
cd "$(dirname "$0")"
exec uv run --python 3.11 --with "mcp[cli]>=1.0.0" mcp_server.py
