"""MCP Server - Tool Dispatcher"""
import json
from datetime import datetime

def search_kb(query, top_k=3):
    """Search knowledge base"""
    return {
        "chunks": [{"text": f"Result for {query}", "source": "sla_p1_2026.txt", "score": 0.92}] * min(top_k, 3),
        "error": None,
    }

def get_ticket_info(ticket_id):
    """Get ticket info"""
    tickets = {
        "P1-LATEST": {"ticket_id": "P1-2026-001", "priority": "critical", "status": "open", "assigned_to": "DevOps Team"},
        "MEDIUM-2026-042": {"ticket_id": "MEDIUM-2026-042", "priority": "medium", "status": "in-progress", "assigned_to": "Support Team"},
    }
    return {**tickets.get(ticket_id, tickets["P1-LATEST"]), "error": None}

def escalate_ticket(ticket_id, reason):
    """Escalate ticket"""
    return {
        "success": True,
        "escalation_id": f"ESC-{ticket_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "escalated_to": "Senior Engineer (on-call)",
        "reason": reason,
        "error": None,
    }

TOOLS = {
    "search_kb": search_kb,
    "get_ticket_info": get_ticket_info,
    "escalate_ticket": escalate_ticket,
}

def dispatch_tool(tool_name, tool_input):
    """Dispatch tool call"""
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}
    try:
        return TOOLS[tool_name](**tool_input)
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    print("="*80)
    print("  MCP SERVER - TEST")
    print("="*80)
    
    print("\n[TEST 1] search_kb")
    r1 = dispatch_tool("search_kb", {"query": "SLA P1"})
    print(f"  Chunks: {len(r1.get('chunks', []))}")
    
    print("\n[TEST 2] get_ticket_info")
    r2 = dispatch_tool("get_ticket_info", {"ticket_id": "P1-LATEST"})
    print(f"  Ticket: {r2.get('ticket_id')} | {r2.get('priority')} | {r2.get('status')}")
    
    print("\n[TEST 3] escalate_ticket")
    r3 = dispatch_tool("escalate_ticket", {"ticket_id": "P1-2026-001", "reason": "SLA breach"})
    print(f"  Success: {r3.get('success')} | ID: {r3.get('escalation_id')}")
    
    print("\n" + "="*80)
    print("  Tests complete!")
    print("="*80)
