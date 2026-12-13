import pytest

pytestmark = pytest.mark.w08


def test_mcp_server_imports_and_tools_work():
    pytest.importorskip("mcp")
    from dd import mcp_server

    assert mcp_server.compute_deadlines("credit", "2026-11-20")["acknowledge_by"] == "2026-12-20"
    assert mcp_server.search_policy("second approver")[0]["source"].endswith(".md")
