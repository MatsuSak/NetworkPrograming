import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    f"http://{os.getenv('OLLAMA_HOST', 'ollama')}:{os.getenv('OLLAMA_PORT', '11434')}",
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp-server:8001")
