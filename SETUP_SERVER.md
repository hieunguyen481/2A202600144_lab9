# 🚀 Setup & Run Backend Server for Demo

## Mục tiêu
Chạy Flask backend server để backend demo.html với live API requests

## Yêu cầu
- Python 3.8+
- pip packages: Flask, Flask-CORS (trong requirements.txt)

---

## 📋 Bước 1: Cài đặt Dependencies

```bash
pip install -r requirements.txt
```

Hoặc chỉ cài Flask:
```bash
pip install flask flask-cors
```

---

## 🎯 Bước 2: Chạy Server

**Mặc định (localhost:5000):**
```bash
python app.py
```

**Port tùy chỉnh:**
```bash
python app.py --port 8080
```

**Debug mode:**
```bash
python app.py --debug
```

**Kết quả:**
```
============================================================
🚀 Multi-Agent Orchestration Demo - Flask Server
============================================================
📍 Server: http://0.0.0.0:5000
🌐 Demo:   http://localhost:5000
📚 API:    http://localhost:5000/api/version
============================================================
```

---

## 🔗 Truy cập Demo

**1. Browser tự động:**
```
http://localhost:5000
```

**2. Hoặc mở trực tiếp:**
- Nếu port 5000: http://localhost:5000
- Nếu port 8080: http://localhost:8080

---

## 📡 API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/` | Serve demo.html |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/query` | Run query qua pipeline |
| `GET` | `/api/traces` | Lấy danh sách traces |
| `GET` | `/api/trace/<id>` | Chi tiết trace theo ID |
| `GET` | `/api/stats` | Thống kê hệ thống |
| `GET` | `/api/test-questions` | Lấy test questions |
| `GET` | `/api/version` | Info API |

---

## 🧪 Test API bằng curl

**Health check:**
```bash
curl http://localhost:5000/api/health
```

**Run query:**
```bash
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query":"SLA P1 là bao lâu?"}'
```

**Lấy traces:**
```bash
curl http://localhost:5000/api/traces
```

**Lấy stats:**
```bash
curl http://localhost:5000/api/stats
```

---

## ⚙️ Troubleshooting

### Port 5000 đang sử dụng

```bash
python app.py --port 8080
```

### Module not found: flask

```bash
pip install flask flask-cors
```

### Chrome CORS error

Flask server có CORS enabled (flask-cors), nên không cần lo

### Unicode error khi chạy query

✅ Đã fix trong graph.py — server tự động handle UTF-8

---

## 📊 Workflow

```
Browser (demo.html)
    ↓
POST /api/query
    ↓
app.py → graph.py → run_graph()
    ↓
Save trace → JSON
    ↓
Return JSON response
    ↓
Demo updates UI
```

---

## 💡 Tips

1. **Giữ server chạy:**
   - Terminal 1: `python app.py`
   - Terminal 2: Làm việc khác

2. **Live reload:**
   - Dùng `--debug` mode nếu sửa app.py
   - Demo.html không cần reload

3. **Xem logs:**
   - Terminal sẽ show query logs:
   ```
   [API] Processing query: SLA P1 là bao lâu?
   ```

4. **Clear old traces:**
   ```bash
   rm artifacts/traces/*.json  # Hoặc
   python -c "import shutil, os; shutil.rmtree('artifacts/traces'); os.makedirs('artifacts/traces')"
   ```

---

## 🎬 Demo Workflow

1. **Khởi động server:**
   ```bash
   python app.py
   ```

2. **Mở demo:**
   ```
   http://localhost:5000
   ```

3. **Nhập query hoặc chọn test case:**
   - Input: "Hoàn tiền Flash Sale bao lâu?"
   - Submit → API call → Route decision → Answer

4. **Xem routing visualization:**
   - Supervisor routes → Worker execution → MCP tools → Final answer

5. **Review stats:**
   - Scroll để xem system statistics

---

## 📝 Notes

- Server tự động load existing traces từ `artifacts/traces/`
- Mỗi query mới tạo trace JSON file mới
- Demo phản ánh real-time trạng thái của system
- API hỗ trợ batch processing qua `/api/traces`

---

## ✅ Kiểm tra

```bash
# Tất cả files tồn tại?
ls -la app.py demo.html graph.py workers/ mcp_server.py

# Cài dependencies?
pip list | grep -E "flask|cors"

# Database ready?
ls artifacts/traces/ | head -5

# Test API
curl -s http://localhost:5000/api/health | python -m json.tool
```

OK! Server siêu ready. 🎉
