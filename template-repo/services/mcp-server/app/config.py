import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))
