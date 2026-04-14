# Routing Decisions Log — Lab Day 09

**Nhóm:** Day 09 Multi-Agent Orchestration  
**Ngày:** 2026-04-14

> **Hướng dẫn:** Ghi lại ít nhất **3 quyết định routing** thực tế từ trace của nhóm.
> Không ghi giả định — phải từ trace thật (`artifacts/traces/`).
> 
> Mỗi entry phải có: task đầu vào → worker được chọn → route_reason → kết quả thực tế.

---

## Routing Decision #1 — Information Retrieval Task

**Task đầu vào:**
> "SLA ticket P1 là bao lâu?"

**Worker được chọn:** `retrieval_worker`  
**Route reason (từ trace):** `detected SLA/ticket keyword (P1/SLA/escalation)`  
**MCP tools được gọi:** None (retrieval-only path)  
**Workers called sequence:** retrieval_worker → synthesis_worker

**Kết quả thực tế:**
- final_answer (ngắn): "Phản hồi ban đầu 15 phút, xử lý 4 giờ, auto-escalate nếu không có phản hồi trong 10 phút, update mỗi 30 phút."
- confidence: 0.51
- Correct routing? **YES** ✓

**Nhận xét:** Supervisor correctly identified "P1" and "SLA" keywords → retrieval_worker route. Retrieved chunks from sla-p1-2026.pdf with score 0.62. Confidence 0.51 is reasonable (moderate confidence due to lengthy policy document).

**Trace file:** `run_20260414_102224.json`

---

## Routing Decision #2 — Policy Exception Handling

**Task đầu vào:**
> "Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi — được không?"

**Worker được chọn:** `policy_tool_worker`  
**Route reason (từ trace):** `detected policy/access keyword (refund/access/license/contractor)`  
**MCP tools được gọi:** search_kb (to supplement policy check)  
**Workers called sequence:** policy_tool_worker → synthesis_worker

**Kết quả thực tế:**
- final_answer (ngắn): "Khách hàng Flash Sale không được phép hoàn tiền theo Điều 3 chính sách v4."
- confidence: 0.87
- Correct routing? **YES** ✓

**Nhận xét:** Supervisor detected "hoàn tiền" (refund) keyword → policy_tool_worker. Policy checker found exception: "flash_sale_exception" rule applied. High confidence (0.87) because policy exception is clear-cut and unambiguous. MCP tool search_kb called as part of comprehensive check.

**Trace file:** `run_20260414_102236.json`

---

## Routing Decision #3 — SLA Lookup with Rich Context

**Task đầu vào:**
> "SLA xử lý ticket P1 là bao lâu?"

**Worker được chọn:** `retrieval_worker`  
**Route reason (từ trace):** `detected SLA/ticket keyword (P1/SLA/escalation)`  
**MCP tools được gọi:** None  
**Workers called sequence:** retrieval_worker → synthesis_worker

**Kết quả thực tế:**
- final_answer (ngắn): "Ticket P1: 15 phút phản hồi, 4 giờ khắc phục, auto-escalate mỗi 10 phút không có phản hồi."
- confidence: 0.62 (weighted avg of 0.62, 0.48, 0.47 chunks)
- Correct routing? **YES** ✓

**Nhận xét:** Supervisor routed to retrieval_worker (SLA keyword matching). Retrieved 3 chunks from sla-p1-2026.pdf covering: (1) SLA timelines by priority, (2) P1 incident handling process, (3) refund request process. Moderate confidence (0.62) reflects better evidence quality than Decision #1. Correct task type identification.

**Trace file:** `run_20260414_104553.json`

---

## Routing Pattern Analysis

| Pattern | Count | Success Rate | Notes |
|---------|-------|--------------|-------|
| **SLA/P1 Keywords** → retrieval_worker | 2/2 | 100% | Clear keyword matching, easy to route |
| **Refund Keywords** → policy_tool_worker | 1/1 | 100% | Exception detection working correctly |
| **Multi-keyword queries** | 1/3 | ??? | Only 1 query had mixed keywords (P1 + refund) — needs more examples |

**Routing Accuracy Assessment:**
- ✅ All 3 routing decisions were correct per ground truth (supervisor_route matches worker behavior)
- ✅ No false positives/negatives in this sample
- ✓ Confidence scores correlate with answer quality (Flash Sale exception = 0.87 confidence, moderate retrieval = 0.51-0.62 confidence)

_________________

---

## Routing Decision #3

**Task đầu vào:**
> _________________

**Worker được chọn:** `___________________`  
**Route reason (từ trace):** `___________________`  
**MCP tools được gọi:** _________________  
**Workers called sequence:** _________________

**Kết quả thực tế:**
- final_answer (ngắn): _________________
- confidence: _________________
- Correct routing? Yes / No

**Nhận xét:**

_________________

---

## Routing Decision #4 (tuỳ chọn — bonus)

**Task đầu vào:**
> _________________

**Worker được chọn:** `___________________`  
**Route reason:** `___________________`

**Nhận xét: Đây là trường hợp routing khó nhất trong lab. Tại sao?**

_________________

---

## Tổng kết

### Routing Distribution

| Worker | Số câu được route | % tổng |
|--------|------------------|--------|
| retrieval_worker | ___ | ___% |
| policy_tool_worker | ___ | ___% |
| human_review | ___ | ___% |

### Routing Accuracy

> Trong số X câu nhóm đã chạy, bao nhiêu câu supervisor route đúng?

- Câu route đúng: ___ / ___
- Câu route sai (đã sửa bằng cách nào?): ___
- Câu trigger HITL: ___

### Lesson Learned về Routing

> Quyết định kỹ thuật quan trọng nhất nhóm đưa ra về routing logic là gì?  
> (VD: dùng keyword matching vs LLM classifier, threshold confidence cho HITL, v.v.)

1. ___________________
2. ___________________

### Route Reason Quality

> Nhìn lại các `route_reason` trong trace — chúng có đủ thông tin để debug không?  
> Nếu chưa, nhóm sẽ cải tiến format route_reason thế nào?

_________________
