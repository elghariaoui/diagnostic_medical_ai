import os
from typing import Any

import httpx

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001")


def call_mcp_tool(tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
    url = MCP_SERVER_URL.rstrip("/") + f"/tool/{tool_name}"
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except Exception as error:
        raise RuntimeError(f"MCP tool call failed for {tool_name}: {error}") from error
