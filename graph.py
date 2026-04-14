"""
graph.py — Supervisor Orchestrator
Sprint 1: Implement AgentState, supervisor_node, route_decision và kết nối graph.

Kiến trúc:
    Input → Supervisor → [retrieval_worker | policy_tool_worker | human_review] → synthesis → Output

Chạy thử:
    python graph.py
    python graph.py "Ticket P1 lúc 2am escalation xảy ra thế nào?"
    python graph.py "Khách hàng yêu cầu hoàn tiền vì sản phẩm lỗi"
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import TypedDict, Literal, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Uncomment nếu dùng LangGraph:
# from langgraph.graph import StateGraph, END

# ─────────────────────────────────────────────
# 1. Shared State — dữ liệu đi xuyên toàn graph
# ─────────────────────────────────────────────

class AgentState(TypedDict):
    # Input
    task: str                           # Câu hỏi đầu vào từ user

    # Supervisor decisions
    route_reason: str                   # Lý do route sang worker nào
    risk_high: bool                     # True → cần HITL hoặc human_review
    needs_tool: bool                    # True → cần gọi external tool qua MCP
    hitl_triggered: bool                # True → đã pause cho human review

    # Worker outputs
    retrieved_chunks: list              # Output từ retrieval_worker
    retrieved_sources: list             # Danh sách nguồn tài liệu
    policy_result: dict                 # Output từ policy_tool_worker
    mcp_tools_used: list                # Danh sách MCP tools đã gọi

    # Final output
    final_answer: str                   # Câu trả lời tổng hợp
    sources: list                       # Sources được cite
    confidence: float                   # Mức độ tin cậy (0.0 - 1.0)

    # Trace & history
    history: list                       # Lịch sử các bước đã qua
    workers_called: list                # Danh sách workers đã được gọi
    supervisor_route: str               # Worker được chọn bởi supervisor
    latency_ms: Optional[int]           # Thời gian xử lý (ms)
    run_id: str                         # ID của run này


def make_initial_state(task: str) -> AgentState:
    """Khởi tạo state cho một run mới."""
    return {
        "task": task,
        "route_reason": "",
        "risk_high": False,
        "needs_tool": False,
        "hitl_triggered": False,
        "retrieved_chunks": [],
        "retrieved_sources": [],
        "policy_result": {},
        "mcp_tools_used": [],
        "final_answer": "",
        "sources": [],
        "confidence": 0.0,
        "history": [],
        "workers_called": [],
        "supervisor_route": "",
        "latency_ms": None,
        "run_id": f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
    }


# ─────────────────────────────────────────────
# 2. Supervisor Node — quyết định route
# ─────────────────────────────────────────────

def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor phân tích task và quyết định:
    1. Route sang worker nào (retrieval_worker, policy_tool_worker, human_review)
    2. Có cần MCP tool không (needs_tool)
    3. Có risk cao cần HITL không (risk_high)

    Routing Rules:
    - Policy Keywords ("hoàn tiền", "refund", "flash sale", "license", "cấp quyền", "access level")
      → policy_tool_worker + needs_tool=True
    - SLA/Ticket Keywords ("P1", "escalation", "sla", "ticket", "interrupt")
      → retrieval_worker
    - Emergency + Unknown Error ("err-xxx") + risk_high
      → human_review
    - Default
      → retrieval_worker
    """
    task = state["task"].lower()
    state["history"].append(f"[supervisor] received task: {state['task'][:100]}...")

    # ─── Initialize ───
    route = "retrieval_worker"
    route_reason = ""
    needs_tool = False
    risk_high = False

    # ─── Check Policy Keywords ───
    policy_keywords = [
        "hoàn tiền", "refund", "flash sale", "khuyến mãi", "promotion",
        "license", "cấp quyền", "access", "level 3", "level3", "contractor",
        "admin access", "permission", "quyền truy cập"
    ]
    if any(kw in task for kw in policy_keywords):
        route = "policy_tool_worker"
        route_reason = "detected policy/access keyword (refund/access/license/contractor)"
        needs_tool = True

    # ─── Check SLA/Ticket Keywords ───
    sla_keywords = [
        "p1", "sla", "ticket", "escalation", "escalate",
        "interrupt", "priority", "urgent", "sự cố", "lỗi", "sự cố"
    ]
    if any(kw in task for kw in sla_keywords) and route == "retrieval_worker":
        route = "retrieval_worker"
        route_reason = "detected SLA/ticket keyword (P1/SLA/escalation)"
        needs_tool = True if "p1" in task or "escalation" in task else False

    # ─── Check Risk Keywords ───
    risk_keywords = [
        "emergency", "khẩn cấp", "2am", "night", "critical",
        "không rõ", "unknown", "err-", "error", "không có"
    ]
    if any(kw in task for kw in risk_keywords):
        risk_high = True
        route_reason += " | risk_high=True"

    # ─── Human Review Override ───
    unknown_error_pattern = any(keyword in task for keyword in ["err-", "error-", "unknown"] )
    if unknown_error_pattern and risk_high:
        route = "human_review"
        route_reason = "unknown error code + high risk → requires human review"

    state["supervisor_route"] = route
    state["route_reason"] = route_reason if route_reason else "default routing rule"
    state["needs_tool"] = needs_tool
    state["risk_high"] = risk_high
    state["history"].append(
        f"[supervisor] route={route} reason={state['route_reason']} risk_high={risk_high} needs_tool={needs_tool}"
    )

    return state


# ─────────────────────────────────────────────
# 3. Route Decision — conditional edge
# ─────────────────────────────────────────────

def route_decision(state: AgentState) -> Literal["retrieval_worker", "policy_tool_worker", "human_review"]:
    """
    Trả về tên worker tiếp theo dựa vào supervisor_route trong state.
    Đây là conditional edge của graph.
    """
    route = state.get("supervisor_route", "retrieval_worker")
    return route  # type: ignore


# ─────────────────────────────────────────────
# 4. Human Review Node — HITL placeholder
# ─────────────────────────────────────────────

def human_review_node(state: AgentState) -> AgentState:
    """
    HITL node: pause và chờ human approval.
    Trong lab này, implement dưới dạng placeholder (in ra warning).

    TODO Sprint 3 (optional): Implement actual HITL với interrupt_before hoặc
    breakpoint nếu dùng LangGraph.
    """
    state["hitl_triggered"] = True
    state["history"].append("[human_review] HITL triggered — awaiting human input")
    state["workers_called"].append("human_review")

    # Placeholder: tự động approve để pipeline tiếp tục
    print(f"\n⚠️  HITL TRIGGERED")
    print(f"   Task: {state['task']}")
    print(f"   Reason: {state['route_reason']}")
    print(f"   Action: Auto-approving in lab mode (set hitl_triggered=True)\n")

    # Sau khi human approve, route về retrieval để lấy evidence
    state["supervisor_route"] = "retrieval_worker"
    state["route_reason"] += " | human approved → retrieval"

    return state


# ─────────────────────────────────────────────
# 5. Import Workers
# ─────────────────────────────────────────────

from workers.retrieval import run as retrieval_run
from workers.policy_tool import run as policy_tool_run
from workers.synthesis import run as synthesis_run


def retrieval_worker_node(state: AgentState) -> AgentState:
    """Wrapper gọi retrieval worker."""
    return retrieval_run(state)


def policy_tool_worker_node(state: AgentState) -> AgentState:
    """Wrapper gọi policy/tool worker."""
    return policy_tool_run(state)


def synthesis_worker_node(state: AgentState) -> AgentState:
    """Wrapper gọi synthesis worker."""
    return synthesis_run(state)


# ─────────────────────────────────────────────
# 6. Trace Logging & Persistence
# ─────────────────────────────────────────────

def _ensure_trace_dir():
    """Tạo artifacts/traces nếu chưa có."""
    trace_dir = Path("./artifacts/traces")
    trace_dir.mkdir(parents=True, exist_ok=True)
    return trace_dir


def save_trace(state: AgentState) -> str:
    """
    Lưu trace dưới dạng JSON.
    Format: artifacts/traces/{run_id}.json

    Returns:
        Đường dẫn file được lưu
    """
    trace_dir = _ensure_trace_dir()
    trace_output = {
        "run_id": state["run_id"],
        "timestamp": datetime.now().isoformat(),
        "task": state["task"],
        "supervisor_route": state["supervisor_route"],
        "route_reason": state["route_reason"],
        "risk_high": state["risk_high"],
        "needs_tool": state["needs_tool"],
        "hitl_triggered": state["hitl_triggered"],
        "workers_called": state["workers_called"],
        "mcp_tools_used": state["mcp_tools_used"],
        "latency_ms": state["latency_ms"],
        "final_answer": state["final_answer"],
        "sources": state["sources"],
        "confidence": state["confidence"],
        "history": state["history"],
    }

    filepath = trace_dir / f"{state['run_id']}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(trace_output, f, indent=2, ensure_ascii=False)

    return str(filepath)


def print_trace_summary(state: AgentState) -> None:
    """In summary của trace ra console."""
    print("\n" + "="*80)
    print(f"  TRACE SUMMARY — {state['run_id']}")
    print("="*80)
    print(f"Task:              {state['task'][:100]}")
    print(f"Route:             {state['supervisor_route']}")
    print(f"Route Reason:      {state['route_reason']}")
    print(f"Workers Called:    {', '.join(state['workers_called'])}")
    print(f"Risk High:         {state['risk_high']}")
    print(f"Needs Tool:        {state['needs_tool']}")
    print(f"Latency:           {state['latency_ms']}ms")
    print(f"Confidence:        {state['confidence']:.2f}")
    print(f"Final Answer:      {state['final_answer'][:80]}...")
    print(f"Sources:           {', '.join(state['sources'])}")
    print("="*80 + "\n")


# ─────────────────────────────────────────────
# 6. Build Graph
# ─────────────────────────────────────────────

def build_graph():
    """
    Xây dựng graph với supervisor-worker pattern.

    Option A (đơn giản — Python thuần): Dùng if/else, không cần LangGraph.
    Option B (nâng cao): Dùng LangGraph StateGraph với conditional edges.

    Lab này implement Option A theo mặc định.
    TODO Sprint 1: Có thể chuyển sang LangGraph nếu muốn.
    """
    # Option A: Simple Python orchestrator
    def run(state: AgentState) -> AgentState:
        import time
        start = time.time()

        # Step 1: Supervisor decides route
        state = supervisor_node(state)

        # Step 2: Route to appropriate worker
        route = route_decision(state)

        if route == "human_review":
            state = human_review_node(state)
            # After human approval, continue with retrieval
            state = retrieval_worker_node(state)
        elif route == "policy_tool_worker":
            state = policy_tool_worker_node(state)
            # Policy worker may need retrieval context first
            if not state["retrieved_chunks"]:
                state = retrieval_worker_node(state)
        else:
            # Default: retrieval_worker
            state = retrieval_worker_node(state)

        # Step 3: Always synthesize
        state = synthesis_worker_node(state)

        state["latency_ms"] = int((time.time() - start) * 1000)
        state["history"].append(f"[graph] completed in {state['latency_ms']}ms")
        return state

    return run


# ─────────────────────────────────────────────
# 7. Public API
# ─────────────────────────────────────────────

_graph = build_graph()


def run_graph(task: str) -> AgentState:
    """
    Entry point: nhận câu hỏi, trả về AgentState với full trace.

    Args:
        task: Câu hỏi từ user

    Returns:
        AgentState với final_answer, trace, routing info, v.v.
    """
    state = make_initial_state(task)
    result = _graph(state)
    return result


# ─────────────────────────────────────────────
# 8. CLI & Testing
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Default test cases nếu không có argument
    test_cases = [
        "Ticket P1 lúc 2am escalation xảy ra thế nào?",
        "Khách hàng yêu cầu hoàn tiền vì sản phẩm lỗi - chính sách nào áp dụng?",
        "Contractor cần Admin Access để sửa P1 khẩn cấp — quy trình tạm thời là gì?",
        "Flash Sale product — khách hàng lỗi sau 24h, refund được không?",
    ]

    # Use CLI argument if provided
    if len(sys.argv) > 1:
        test_cases = [" ".join(sys.argv[1:])]

    print(f"\n🚀 Sprint 1 - Supervisor Orchestrator")
    print(f"   Running {len(test_cases)} test case(s)\n")

    for i, task in enumerate(test_cases, 1):
        print(f"\n[TEST {i}] Task: {task}")
        print("-" * 80)

        # Run graph
        state = run_graph(task)

        # Print trace summary
        print_trace_summary(state)

        # Save trace to file
        trace_file = save_trace(state)
        print(f"✅ Trace saved to: {trace_file}\n")


def save_trace(state: AgentState, output_dir: str = "./artifacts/traces") -> str:
    """Lưu trace ra file JSON."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{output_dir}/{state['run_id']}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    return filename


# ─────────────────────────────────────────────
# 8. Manual Test
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("Day 09 Lab — Supervisor-Worker Graph")
    print("=" * 60)

    test_queries = [
        "SLA xử lý ticket P1 là bao lâu?",
        "Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi — được không?",
        "Cần cấp quyền Level 3 để khắc phục P1 khẩn cấp. Quy trình là gì?",
    ]

    for query in test_queries:
        print(f"\n▶ Query: {query}")
        result = run_graph(query)
        print(f"  Route   : {result['supervisor_route']}")
        print(f"  Reason  : {result['route_reason']}")
        print(f"  Workers : {result['workers_called']}")
        print(f"  Answer  : {result['final_answer'][:100]}...")
        print(f"  Confidence: {result['confidence']}")
        print(f"  Latency : {result['latency_ms']}ms")

        # Lưu trace
        trace_file = save_trace(result)
        print(f"  Trace saved → {trace_file}")

    print("\n✅ graph.py test complete. Implement TODO sections in Sprint 1 & 2.")
