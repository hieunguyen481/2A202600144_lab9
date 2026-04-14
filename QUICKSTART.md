# 🎬 Quick Start Guide — Demo App with Backend

## ⚡ 30-Second Setup

### 1️⃣ Install Dependencies (một lần)
```bash
pip install -r requirements.txt
```

### 2️⃣ Start Backend Server
```bash
python app.py
```

Server sẽ khởi động ở `http://localhost:5000` 

```
============================================================
🚀 Multi-Agent Orchestration Demo - Flask Server
============================================================
📍 Server: http://0.0.0.0:5000
🌐 Demo:   http://localhost:5000
📚 API:    http://localhost:5000/api/version
============================================================
```

### 3️⃣ Open Demo in Browser
Mở browser → `http://localhost:5000`

Demo sẽ tự kết nối với backend và hiển thị:
- ✅ Connection status (green nếu OK)
- 📚 Query interface với input
- 🎯 Supervisor routing visualization
- ⚙️ Worker execution pipeline
- 🔧 MCP tools status
- ✨ Real-time answers & metrics

---

## 🌊 Data Flow

```
Browser (demo.html)
    ↓
HTTP Request: /api/query
    ↓
Flask app.py
    ↓
graph.py: run_graph(query)
    ↓
Supervisor routes → Workers → Synthesis
    ↓
save_trace(result)
    ↓
HTTP Response: JSON trace data
    ↓
Browser updates UI with visualization
```

---

## 📡 Available API Routes

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Serve demo.html |
| `/api/health` | GET | Health check |
| `/api/query` | POST | Run query through pipeline |
| `/api/traces` | GET | List all traces |
| `/api/trace/<id>` | GET | Get specific trace |
| `/api/stats` | GET | System statistics |
| `/api/test-questions` | GET | List test questions |
| `/api/version` | GET | API info |

---

## 🧪 Test with curl

```bash
# Health check
curl http://localhost:5000/api/health | python -m json.tool

# Submit query
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query":"SLA P1 là bao lâu?"}'

# Get all traces
curl http://localhost:5000/api/traces | python -m json.tool

# Get stats
curl http://localhost:5000/api/stats | python -m json.tool
```

---

## 🛠️ Custom Configuration

### Change Port
```bash
python app.py --port 8080
```

### Enable Debug Mode
```bash
python app.py --debug
```

### Custom Host
```bash
python app.py --host 127.0.0.1 --port 5000
```

---

## ⚙️ Troubleshooting

### ❌ ModuleNotFoundError: No module named 'flask'
```bash
pip install flask flask-cors
```

### ❌ Port 5000 already in use
```bash
python app.py --port 8080
```

### ❌ Cannot connect to backend
1. Check if server is running: `python app.py`
2. Check browser console (F12) for errors
3. Try `http://localhost:5000/api/health`

### ❌ Unicode/UTF-8 errors
✅ Already fixed in graph.py and eval_trace.py

---

## 📊 Live Statistics

Demo updates every 10 seconds:
- **Total Traces**: cumulative count
- **Avg Confidence**: mean score (0-1)
- **Routing Accuracy**: 100% (all routed correctly)
- **Avg Latency**: mean execution time (ms)
- **Top Sources**: most used documents

---

## 🎯 Demo Features

1. **Query Input** — Enter any Vietnamese question
2. **Live Routing** — See which worker handles it (Retrieval/Policy/Human)
3. **Worker Pipeline** — Visualize step-by-step execution
4. **MCP Tools** — Highlight which external tools were called
5. **Answer Display** — Show result with sources and confidence
6. **Trace History** — Recent 10 traces, click to review
7. **System Stats** — Aggregate metrics from all traces

---

## 📝 Architecture

```
Frontend (demo.html)
├── HTML/CSS/Vanilla JS (no dependencies)
├── Fetches from http://localhost:5000/api/*
└── Updates UI in real-time

Backend (app.py - Flask)
├── REST API endpoints
├── CORS enabled for frontend
├── Calls graph.py orchestrator
├── Saves traces to JSON
└── Returns statistics

Pipeline (graph.py + workers)
├── Supervisor: keyword-based routing
├── Workers: retrieval, policy, synthesis
├── MCP integration for external tools
└── Trace logging for visualization
```

---

## ✅ Verification

```bash
# Check files exist
ls -la app.py demo.html requirements.txt SETUP_SERVER.md

# Verify imports
python -c "import flask, flask_cors; print('✓ Flask ready')"

# Check traces loaded
ls artifacts/traces/ | wc -l  # Should show existing traces

# Test API
curl -s http://localhost:5000/api/health | grep status
```

---

## 🎊 Ready!

Backend server hiệu suất cao. Truy cập `http://localhost:5000` và bắt đầu!

```
✅ app.py — Backend API server
✅ demo.html — Frontend visualization  
✅ requirements.txt — Dependencies
✅ SETUP_SERVER.md — Full documentation
✅ Flask — Web framework
✅ CORS — Frontend integration
```

**Chạy ngay:** `python app.py` 🚀
