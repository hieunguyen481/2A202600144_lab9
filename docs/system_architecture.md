# System Architecture — Lab Day 09

**Nhóm:** Day 09 Multi-Agent  
**Ngày:** 2026-04-14  
**Version:** 1.0

---

## 1. Tổng quan kiến trúc

> Mô tả ngắn hệ thống của nhóm: chọn pattern gì, gồm những thành phần nào.

**Pattern đã chọn:** Supervisor-Worker  
**Lý do chọn pattern này (thay vì single agent):**

- Simple to debug: Routing logic isolated from domain workers
- Scalable: Add new workers without touching supervisor
- Testable: Each worker tested independently
- Auditable: Complete trace of routing decisions with `route_reason`
- Composable: Workers are stateless, state flows through `AgentState` dict

---

## 2. Sơ đồ Pipeline

> Vẽ sơ đồ pipeline dưới dạng text, Mermaid diagram, hoặc ASCII art.
> Yêu cầu tối thiểu: thể hiện rõ luồng từ input → supervisor → workers → output.

**Ví dụ (ASCII art):**
```
User Request
     │
     ▼
┌──────────────┐
│  Supervisor  │  ← route_reason, risk_high, needs_tool
└──────┬───────┘
       │
   [route_decision]
       │
  ┌────┴────────────────────┐
  │                         │
  ▼                         ▼
Retrieval Worker     Policy Tool Worker
  (evidence)           (policy check + MCP)
  │                         │
  └─────────┬───────────────┘
            │
            ▼
      Synthesis Worker
        (answer + cite)
            │
            ▼
         Output
```

**Sơ đồ thực tế của nhóm:**

```
User Query (Tiếng Việt)
     │
     ▼
[Supervisor Node - graph.py]
  ├─ Keyword detection: "P1", "SLA", "refund", "cấp quyền", etc.
  ├─ Output: route_reason, risk_high flag, needs_tool flag
  │
  ├→ route = "retrieval_worker"    [SLA/P1 keywords]
  ├→ route = "policy_tool_worker"  [refund/access keywords]
  └→ route = "human_review"        [unknown errors]
     │
     ▼
[Routing Decision - route_to_worker()]
     │
     ├──────────────────┬──────────────────┐
     ▼                  ▼                  ▼
[Retrieval Worker]  [Policy Worker]  [Human Review]
   ChromaDB           Rules +           (not impl.)
   OpenAI embed       MCP calls
     │                  │
     └──────────┬───────┘
                ▼
          [Synthesis Worker - workers/synthesis.py]
            LLM (GPT-4o-mini)
            + confidence scoring
            + citation formatting
                │
                ▼
          [Final Output]
            answer + sources + confidence
```

---

## 3. Vai trò từng thành phần

### Supervisor (`graph.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Routing logic only — decide which worker handles the task, NEVER answer questions |
| **Input** | task: str (user query) |
| **Output** | supervisor_route, route_reason, risk_high, needs_tool |
| **Routing logic** | Keyword matching: "P1"/"SLA"/"escalation"→retrieval_worker; "refund"/"license"/"cấp quyền"→policy_tool_worker; unknown→human_review |
| **HITL condition** | risk_high=True OR unknown route → needs human review |

### Retrieval Worker (`workers/retrieval.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Dense semantic search on ChromaDB + ranking |
| **Embedding model** | OpenAI text-embedding-3-small (prefers OpenAI, falls back to Sentence Transformers) |
| **Top-k** | 3 (retrieve top 3 chunks per query) |
| **Stateless?** | Yes — can test independent of graph state |

### Policy Tool Worker (`workers/policy_tool.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Rule-based policy checking + MCP tool integration |
| **MCP tools gọi** | search_kb(), get_ticket_info(), escalate_ticket() |
| **Exception cases xử lý** | Flash Sale (no refund), Digital Products (no refund), Activated Products (no refund), Contractor + emergency (conditional level 2 access) |

### Synthesis Worker (`workers/synthesis.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **LLM model** | GPT-4o-mini (OpenAI) |
| **Temperature** | 0.3 (low — prefer consistency over creativity) |
| **Grounding strategy** | Only use provided chunks, cite sources as [filename] |
| **Abstain condition** | No chunks → confidence 0.1; policy blocks → confidence 0.3; otherwise avg(chunk_scores) |

### MCP Server (`mcp_server.py`)

| Tool | Input | Output |
|------|-------|--------|
| search_kb | query, top_k | {chunks, source_count, error} |
| get_ticket_info | ticket_id | {ticket_id, priority, status, assigned_to, error} |
| escalate_ticket | ticket_id, reason | {success, escalation_id, timestamp, error} |

---

## 4. Shared State Schema

> Liệt kê các fields trong AgentState và ý nghĩa của từng field.

| Field | Type | Mô tả | Ai đọc/ghi |
|-------|------|-------|-----------|
| task | str | Câu hỏi đầu vào | supervisor đọc |
| supervisor_route | str | Worker được chọn | supervisor ghi |
| route_reason | str | Lý do route (keyword matched / risk_high) | supervisor ghi |
| retrieved_chunks | list | Evidence từ retrieval | retrieval ghi, synthesis đọc |
| retrieved_sources | list | File sources (policy_refund_v4.txt, etc.) | retrieval ghi, synthesis đọc |
| policy_result | dict | Kết quả kiểm tra policy | policy_tool ghi, synthesis đọc |
| mcp_tools_used | list | Tool calls đã thực hiện (dispatch_tool calls) | policy_tool ghi |
| final_answer | str | Câu trả lời cuối | synthesis ghi |
| confidence | float | Mức tin cậy [0.0 - 1.0] | synthesis ghi |
| latency_ms | int | Thời gian thực thi (milliseconds) | graph.py ghi |

---

## 5. Lý do chọn Supervisor-Worker so với Single Agent (Day 08)

| Tiêu chí | Single Agent (Day 08) | Supervisor-Worker (Day 09) |
|----------|----------------------|--------------------------|
| Debug khi sai | Khó — không rõ lỗi ở đâu | Dễ hơn — test từng worker độc lập |
| Thêm capability mới | Phải sửa toàn prompt | Thêm worker/MCP tool riêng |
| Routing visibility | Không có | Có route_reason trong trace |
| Latency | Nhanh hơn (1 LLM call) | Chậm hơn (multiple LLM calls) |
| Accuracy trên complex queries | Medium | Cao hơn (specialized per task type) |

**Nhóm điền thêm quan sát từ thực tế lab:**

- Multi-agent dễ debug hơn: khi output sai, biết ngay là supervisor routing sai hay worker sai
- Supervisor routing là pure logic (không LLM), nên dễ modify test cases
- Mỗi worker có thể test riêng lẻ: `python workers/retrieval.py`, etc.
- Trace format cho phép audit trail đầy đủ: mỗi decision có `route_reason`

---

## 6. Giới hạn và điểm cần cải tiến

> Nhóm mô tả những điểm hạn chế của kiến trúc hiện tại.

1. **Keyword-based routing is brittle**: Multi-hop questions (e.g. "Can I refund a P1 urgent ticket?") may match multiple keywords → hard route decision
   - Solution: Use LLM for routing (more flexible but slower & more costly)

2. **No learning/adaptation**: Routing rules are hard-coded (no A/B testing or feedback loop)
   - Solution: Add routing confidence scoring, log misroutes, periodically retrain supervisor

3. **MCP calls are sequential**: Policy tool calls 3 MCP tools in order (search_kb → get_ticket_info → escalate)
   - Solution: Parallel MCP calls (async dispatch) for faster latency

4. **Abstention logic is simplistic**: Confidence score only uses chunk scores, ignores other signals (e.g. retrieval latency, policy conflict)
   - Solution: Learn confidence from annotation data (e.g. user feedback on answers)

5. **No fallback strategy**: If supervisor_route fails, system returns error instead of trying alternate route
   - Solution: Add fallback logic (e.g. if retrieval_worker fails, try policy_tool_worker)
