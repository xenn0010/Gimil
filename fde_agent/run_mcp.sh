#!/bin/bash
source venv/bin/activate
# Run the FastMCP server
# This will expose it on stdio by default, or you can add --transport sse
python -m src.interface.mcp_server
