"""MCP Server entry point (HTTP transport)."""

from mcp.server.transport_security import TransportSecuritySettings

from .config import MCP_HOST, MCP_PORT
from .tools import mcp

if __name__ == "__main__":
    mcp.settings.host = MCP_HOST
    mcp.settings.port = MCP_PORT
    # Docker ネットワーク内サービスのため、サービス名 (mcp-server:8001) での
    # アクセスを許可する目的で DNS リバインディング保護を無効化する。
    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
    mcp.run(transport="streamable-http")
