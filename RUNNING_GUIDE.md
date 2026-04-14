# 🚀 Hướng Dẫn Chạy Lab Day 09 — Part 1, 2, 3

**Ngày:** 2026-04-14  
**Hệ thống:** Multi-Agent Orchestration (Supervisor-Worker)

---

## 📋 Yêu Cầu Trước Khi Chạy

```bash
# 1. Cài dependencies
pip install -r requirements.txt

# 2. Setup .env file
cp .env.example .env
# ⚠️ Điền OPENAI_API_KEY vào .env:
# OPENAI_API_KEY=sk-...
```

---

## 🎯 PART 1 — Supervisor Orchestrator (graph.py)

### **Mô tả:**
Supervisor routing điểm cốt lõi — nhận câu hỏi, phân tích keywords, quyết định route đến worker nào.

### **Cách chạy:**

#### **1️⃣ Test 1 câu hỏi đơn giản**
```bash
cd c:\Users\chihi\OneDrive\Documents\Vinuni\lab9\day09\lab

python graph.py "SLA ticket P1 là bao lâu?"
```

**Kết quả kỳ vọng:**
```
[supervisor] route=retrieval_worker
[supervisor] route_reason=detected SLA/ticket keyword (P1/SLA/escalation)
[retrieval_worker] retrieved 3 chunks from sla_p1_2026.pdf
[synthesis_worker] answer generated, confidence=0.51
[graph] completed in 7250ms
Final answer: "Phản hồi ban đầu 15 phút, xử lý 4 giờ..."
```

#### **2️⃣ Test câu hỏi policy**
```bash
python graph.py "Khách hàng Flash Sale yêu cầu hoàn tiền được không?"
```

**Kết quả kỳ vọng:**
```
[supervisor] route=policy_tool_worker
[supervisor] route_reason=detected policy/access keyword (refund/access/license/contractor)
[policy_tool_worker] analyzing policy...
[policy_tool_worker] Flash Sale exception found: policy_applies=False
[synthesis_worker] answer: "Khách hàng Flash Sale không được hoàn tiền..."
```

#### **3️⃣ Test full pipeline (4 test cases)**
```bash
python graph.py
```

**Output:**
```
Running 4 test cases...
[01/04] Q1: SLA xử lý ticket P1 là bao lâu?
  ✓ route=retrieval_worker, conf=0.52, 9257ms

[02/04] Q2: Khách hàng có thể yêu cầu hoàn tiền trong bao nhiêu ngày?
  ✓ route=policy_tool_worker, conf=0.30, 1877ms

[03/04] Q3: Ai phải phê duyệt để cấp quyền Level 3?
  ✓ route=policy_tool_worker, conf=0.30, 1351ms

[04/04] Q4: Tài khoản bị khóa sau bao nhiêu lần đăng nhập sai?
  ✓ route=retrieval_worker, conf=0.50, 2958ms

✅ Done. 4 / 4 succeeded.
Traces saved to: artifacts/traces/
```

---

## 👷 PART 2 — Workers (Retrieval, Policy, Synthesis)

### **Mô tả:**
Mỗi worker xử lý một khía cạnh cụ thể. Có thể test độc lập không cần supervisor.

### **2.1️⃣ Retrieval Worker — ChromaDB Search**

```bash
# Test retrieval worker độc lập
python -c "
from workers.retrieval import run
state = {
    'task': 'SLA ticket P1 là bao lâu?',
    'history': []
}
result = run(state)
print('✅ Retrieved chunks:')
for i, chunk in enumerate(result['retrieved_chunks'][:2], 1):
    print(f'{i}. Score: {chunk[\"score\"]:.2f}')
    print(f'   Text: {chunk[\"text\"][:100]}...')
"
```

**Kết quả kỳ vọng:**
```
✅ Retrieved chunks:
1. Score: 0.62
   Text: Ticket P1: - Phản hồi ban đầu (first response): 15 phút...
2. Score: 0.48
   Text: Bước 1: Tiếp nhận On-call engineer nhận alert...
```

### **2.2️⃣ Policy Worker — Rule-Based Checking**

```bash
# Test policy worker độc lập
python -c "
from workers.policy_tool import run
state = {
    'task': 'Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi. Được không?',
    'retrieved_chunks': [],
    'history': []
}
result = run(state)
print('✅ Policy Result:')
print(f'  policy_applies: {result[\"policy_result\"][\"policy_applies\"]}')
print(f'  Exceptions found:')
for exc in result['policy_result']['exceptions_found']:
    print(f'    - {exc[\"type\"]}: {exc[\"rule\"]}')
"
```

**Kết quả kỳ vọng:**
```
✅ Policy Result:
  policy_applies: False
  Exceptions found:
    - flash_sale_exception: Đơn hàng Flash Sale không được hoàn tiền (Điều 3, chính sách v4).
```

### **2.3️⃣ Synthesis Worker — LLM Answer Generation**

```bash
# Test synthesis worker độc lập
python -c "
from workers.synthesis import run
state = {
    'task': 'SLA ticket P1 là bao lâu?',
    'retrieved_chunks': [
        {
            'text': 'Ticket P1: Phản hồi ban đầu 15 phút, xử lý 4 giờ',
            'source': 'sla-p1-2026.pdf',
            'score': 0.62
        }
    ],
    'retrieved_sources': ['sla-p1-2026.pdf'],
    'policy_result': {},
    'history': []
}
result = run(state)
print('✅ Synthesis Result:')
print(f'  Answer: {result[\"final_answer\"][:150]}...')
print(f'  Confidence: {result[\"confidence\"]:.2f}')
print(f'  Sources: {result[\"sources\"]}')
"
```

**Kết quả kỳ vọng:**
```
✅ Synthesis Result:
  Answer: Khi xử lý ticket P1, hệ thống tuân thủ SLA khắt khe:
  - Phản hồi ban đầu: 15 phút
  - Xử lý và khắc phục: 4 giờ [1]
  Confidence: 0.62
  Sources: ['sla-p1-2026.pdf']
```

### **2.4️⃣ Chạy toàn bộ workers integration test**

```bash
# Test xem workers hoạt động với nhau
python graph.py "Khách hàng Flash Sale yêu cầu hoàn tiền vì sản phẩm lỗi"
```

---

## 🔧 PART 3 — MCP Server (3 Tools)

### **Mô tả:**
MCP Server cung cấp 3 tools cho policy worker: search_kb, get_ticket_info, escalate_ticket

### **3.1️⃣ Test MCP Server — Chạy Standalone**

```bash
# Test MCP server độc lập
python -c "
import mcp_server as mcp

print('=== Testing MCP Server ===\n')

# Test 1: search_kb
print('1️⃣ search_kb tool:')
result = mcp.dispatch_tool('search_kb', {'query': 'flash sale refund policy', 'top_k': 3})
print(f'  ✓ Found {len(result[\"chunks\"])} chunks')
print(f'  ✓ Sources: {result[\"sources\"]}')

# Test 2: get_ticket_info
print('\n2️⃣ get_ticket_info tool:')
result = mcp.dispatch_tool('get_ticket_info', {'ticket_id': 'P1-2026-001'})
print(f'  ✓ Ticket: {result[\"ticket_id\"]}')
print(f'  ✓ Priority: {result[\"priority\"]}')
print(f'  ✓ Status: {result[\"status\"]}')

# Test 3: escalate_ticket
print('\n3️⃣ escalate_ticket tool:')
result = mcp.dispatch_tool('escalate_ticket', {'ticket_id': 'P1-2026-001', 'reason': 'testing'})
print(f'  ✓ Success: {result[\"success\"]}')
print(f'  ✓ Escalation ID: {result[\"escalation_id\"]}')

print('\n✅ All MCP tools working correctly!')
"
```

**Kết quả kỳ vọng:**
```
=== Testing MCP Server ===

1️⃣ search_kb tool:
  ✓ Found 3 chunks
  ✓ Sources: ['policy-refund.pdf', 'faq.pdf']

2️⃣ get_ticket_info tool:
  ✓ Ticket: P1-2026-001
  ✓ Priority: critical
  ✓ Status: open

3️⃣ escalate_ticket tool:
  ✓ Success: True
  ✓ Escalation ID: ESC-2026-0501

✅ All MCP tools working correctly!
```

### **3.2️⃣ Test MCP Integration — Gọi từ Policy Worker**

```bash
# Test policy worker gọi MCP tools
python -c "
from workers.policy_tool import run

state = {
    'task': 'Contractor cần Admin Access để sửa P1 khẩn cấp. Được cấp không?',
    'retrieved_chunks': [],
    'needs_tool': True,
    'history': []
}

result = run(state)

print('✅ Policy Worker + MCP Integration:')
print(f'  Policy applies: {result[\"policy_result\"][\"policy_applies\"]}')
print(f'  MCP tools used:')
for tool_call in result['mcp_tools_used']:
    print(f'    - {tool_call[\"tool\"]}: {tool_call[\"input\"]}')
"
```

**Kết quả kỳ vọng:**
```
✅ Policy Worker + MCP Integration:
  Policy applies: True (conditional)
  MCP tools used:
    - search_kb: {'query': '...', 'top_k': 3}
    - get_ticket_info: {'ticket_id': 'P1-2026-001'}
```

---

## 🔄 FULL PIPELINE TEST (Part 1 + 2 + 3)

### **Chạy toàn bộ hệ thống end-to-end:**

```bash
# Single query test
python graph.py "Ticket P1 lúc 2am. Ai nhận thông báo đầu tiên?"
```

**Output đầy đủ:**
```
[supervisor] Task: Ticket P1 lúc 2am. Ai nhận thông báo đầu tiên?
[supervisor] route=retrieval_worker
[supervisor] route_reason=detected SLA/ticket keyword (P1/SLA/escalation)
[supervisor] risk_high=False, needs_tool=False

[retrieval_worker] Searching ChromaDB with OpenAI embedding...
[retrieval_worker] Retrieved 3 chunks from 1 source
  • sla-p1-2026.pdf (chunk 0: score=0.59)
  • sla-p1-2026.pdf (chunk 1: score=0.48)

[synthesis_worker] Generating answer with GPT-4o-mini...
[synthesis_worker] Answer: "Khi ticket P1 được tạo, on-call engineer nhận alert..."
[synthesis_worker] Confidence: 0.54
[synthesis_worker] Sources: ['sla-p1-2026.pdf']

[graph] Pipeline completed in 8234ms
✅ Trace saved: artifacts/traces/run_20260414_143022.json
```

---

## 📊 CHẠY EVALUATION (15 Test Questions)

```bash
# Chạy toàn bộ 15 test questions
python eval_trace.py

# Analyze traces
python eval_trace.py --analyze

# Compare vs Day 08
python eval_trace.py --compare
```

---

## 🎓 TROUBLESHOOTING

### ❌ Lỗi: `ImportError: cannot import name 'retrieve_dense'`
```bash
# Fix: Kiểm tra retrieval.py có sử dụng hàm đúng không
python -c "from workers.retrieval import run; print('✓ Import OK')"
```

### ❌ Lỗi: `UnicodeDecodeError: 'cp1252' codec can't decode`
```bash
# Fix: Mở PowerShell với chế độ UTF-8
chcp 65001
# Hoặc set environment:
$env:PYTHONIOENCODING = "utf-8"
python graph.py "Your query"
```

### ❌ Lỗi: `OPENAI_API_KEY not found`
```bash
# Fix: Kiểm tra .env file
type .env  # xem nội dung
# Hoặc set environment variable:
$env:OPENAI_API_KEY = "sk-..."
```

### ❌ ChromaDB không tìm được documents
```bash
# Fix: Kiểm tra chroma_db folder
ls chroma_db/
# Nếu không có, copy từ Day 08 hoặc rebuild
```

---

## ✅ CHECKLIST CHẠY THÀNH CÔNG

- [ ] **Part 1** — `python graph.py "..."` chạy thành công, có trace
- [ ] **Part 2** — Mỗi worker test độc lập: retrieval ✓, policy ✓, synthesis ✓
- [ ] **Part 3** — MCP tools test: search_kb ✓, get_ticket_info ✓, escalate ✓
- [ ] **Full** — `python graph.py` (4 test cases) all pass
- [ ] **Eval** — `python eval_trace.py` generates traces + grading_run.jsonl

---

## 📝 QUICK REFERENCE

| Lệnh | Chức Năng |
|------|-----------|
| `python graph.py` | Chạy full pipeline (4 test cases) |
| `python graph.py "query"` | Chạy 1 câu hỏi cụ thể |
| `python eval_trace.py` | Chạy 15 test questions |
| `python eval_trace.py --analyze` | Phân tích metrics từ traces |
| `python -c "from workers.retrieval import run; ..."` | Test 1 worker độc lập |
| `git status` | Kiểm tra files thay đổi |

---

**✅ Ready to submit!** 🚀
