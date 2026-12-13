"""Week 8: expose DisputeDesk's read-only tools over MCP so any MCP client (Claude Desktop, Claude Code,
your own agent) can use them. Requires the MCP Python SDK 2.x:  pip install "mcp>=2"

Run (stdio, for desktop clients):   python -m dd.mcp_server
Write actions are deliberately NOT exposed here: approvals stay inside DisputeDesk's own UI.
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer  # MCP Python SDK 2.x (1.x called this FastMCP)

from . import tools as T
from .rag import index

mcp = MCPServer("disputedesk")


@mcp.tool()
def compute_deadlines(product: str, received: str) -> dict:
    """Regulatory decision dates for a card dispute. product is 'debit' or 'credit'; received is YYYY-MM-DD."""
    return T.compute_deadlines(product, received)


@mcp.tool()
def search_transactions(card_id: str, merchant: str | None = None, amount: float | None = None) -> dict:
    """Search one card's posted transactions by merchant name and/or exact amount."""
    return T.search_transactions(card_id, merchant, amount)


@mcp.tool()
def find_duplicates(txn_id: str) -> dict:
    """Find postings with the same merchant and amount within 3 days of the given transaction."""
    return T.find_duplicates(txn_id)


@mcp.tool()
def search_policy(question: str) -> list[dict]:
    """Return the most relevant excerpts from the dispute policy library."""
    return [{"source": c.source, "text": c.text} for c in index().search(question, k=4)]


if __name__ == "__main__":
    mcp.run()
