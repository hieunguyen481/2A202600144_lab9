"""
app.py — Flask Backend Server for Demo Web App
Lab Day 09 — Multi-Agent Orchestration

Cách chạy:
  python app.py              # Run on http://localhost:5000
  python app.py --debug      # Debug mode
  python app.py --port 8080  # Custom port
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import json
import os
from datetime import datetime
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from graph import run_graph, save_trace

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
TRACES_DIR = "artifacts/traces"
os.makedirs(TRACES_DIR, exist_ok=True)

# ============================================================================
# ROUTES
# ============================================================================

@app.route('/')
def index():
    """Serve demo.html"""
    return send_file('demo.html')

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        "status": "ok",
        "message": "Multi-Agent Orchestration API is running",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0"
    })

@app.route('/api/query', methods=['POST'])
def query():
    """
    Run query through graph pipeline
    
    Request:
      {
        "query": "SLA ticket P1 là bao lâu?"
      }
    
    Response:
      {
        "success": true,
        "run_id": "run_2026-04-14_143022",
        "task": "SLA ticket P1 là bao lâu?",
        "supervisor_route": "retrieval_worker",
        "route_reason": "detected SLA/ticket keyword (P1/SLA/escalation)",
        "workers_called": ["retrieval_worker", "synthesis_worker"],
        "mcp_tools_used": [],
        "retrieved_sources": ["sla-p1-2026.pdf"],
        "final_answer": "...",
        "confidence": 0.62,
        "latency_ms": 9257,
        "timestamp": "2026-04-14T14:30:22"
      }
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({
                "success": False,
                "error": "Missing 'query' field in request"
            }), 400
        
        query_text = data['query'].strip()
        
        if not query_text:
            return jsonify({
                "success": False,
                "error": "Query cannot be empty"
            }), 400
        
        print(f"\n[API] Processing query: {query_text}")
        
        # Run graph
        result = run_graph(query_text)
        
        # Save trace
        trace_file = save_trace(result)
        
        return jsonify({
            "success": True,
            "run_id": result.get("run_id"),
            "task": result.get("task"),
            "supervisor_route": result.get("supervisor_route"),
            "route_reason": result.get("route_reason"),
            "risk_high": result.get("risk_high"),
            "workers_called": result.get("workers_called"),
            "mcp_tools_used": result.get("mcp_tools_used"),
            "retrieved_sources": result.get("retrieved_sources"),
            "final_answer": result.get("final_answer"),
            "confidence": result.get("confidence"),
            "latency_ms": result.get("latency_ms"),
            "hitl_triggered": result.get("hitl_triggered"),
            "timestamp": result.get("timestamp"),
            "trace_file": trace_file
        })
    
    except Exception as e:
        print(f"[API] Error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/traces', methods=['GET'])
def get_traces():
    """
    Get list of all traces
    
    Response:
      {
        "success": true,
        "traces": [
          {
            "run_id": "run_2026-04-14_143022",
            "task": "SLA ticket P1 là bao lâu?",
            "route": "retrieval_worker",
            "confidence": 0.62,
            "latency_ms": 9257,
            "timestamp": "2026-04-14T14:30:22"
          },
          ...
        ],
        "total": 5
      }
    """
    try:
        traces = []
        
        if os.path.exists(TRACES_DIR):
            for filename in sorted(os.listdir(TRACES_DIR)):
                if filename.endswith('.json'):
                    filepath = os.path.join(TRACES_DIR, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            trace = json.load(f)
                            traces.append({
                                "run_id": trace.get("run_id"),
                                "task": trace.get("task"),
                                "route": trace.get("supervisor_route"),
                                "confidence": trace.get("confidence"),
                                "latency_ms": trace.get("latency_ms"),
                                "timestamp": trace.get("timestamp")
                            })
                    except json.JSONDecodeError:
                        continue
        
        return jsonify({
            "success": True,
            "traces": traces,
            "total": len(traces)
        })
    
    except Exception as e:
        print(f"[API] Error fetching traces: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/trace/<trace_id>', methods=['GET'])
def get_trace(trace_id):
    """
    Get detailed trace by ID
    
    Response: Full trace JSON
    """
    try:
        trace_file = os.path.join(TRACES_DIR, f"{trace_id}.json")
        
        if not os.path.exists(trace_file):
            return jsonify({
                "success": False,
                "error": f"Trace '{trace_id}' not found"
            }), 404
        
        with open(trace_file, 'r', encoding='utf-8') as f:
            trace = json.load(f)
        
        return jsonify({
            "success": True,
            "trace": trace
        })
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """
    Get system statistics from all traces
    
    Response:
      {
        "success": true,
        "total_traces": 31,
        "routing_distribution": {
          "retrieval_worker": 14,
          "policy_tool_worker": 17
        },
        "avg_confidence": 0.512,
        "avg_latency_ms": 3640,
        "mcp_usage_rate": 0.51,
        "hitl_rate": 0.032,
        "top_sources": [
          ["sla-p1-2026.pdf", 7],
          ["refund-v4.pdf", 4]
        ]
      }
    """
    try:
        traces = []
        routing_counts = {}
        confidences = []
        latencies = []
        mcp_calls = 0
        hitl_count = 0
        sources_count = {}
        
        if os.path.exists(TRACES_DIR):
            for filename in os.listdir(TRACES_DIR):
                if filename.endswith('.json'):
                    filepath = os.path.join(TRACES_DIR, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            trace = json.load(f)
                            
                            # Routing distribution
                            route = trace.get('supervisor_route', 'unknown')
                            routing_counts[route] = routing_counts.get(route, 0) + 1
                            
                            # Confidence and latency
                            if trace.get('confidence'):
                                confidences.append(trace['confidence'])
                            if trace.get('latency_ms'):
                                latencies.append(trace['latency_ms'])
                            
                            # MCP tools
                            if trace.get('mcp_tools_used'):
                                mcp_calls += len(trace['mcp_tools_used'])
                            
                            # HITL
                            if trace.get('hitl_triggered'):
                                hitl_count += 1
                            
                            # Sources
                            for source in trace.get('retrieved_sources', []):
                                sources_count[source] = sources_count.get(source, 0) + 1
                    
                    except json.JSONDecodeError:
                        continue
        
        total = len(routing_counts) if routing_counts else 0
        
        return jsonify({
            "success": True,
            "total_traces": sum(routing_counts.values()) if routing_counts else 0,
            "routing_distribution": routing_counts,
            "avg_confidence": round(sum(confidences) / len(confidences), 3) if confidences else 0,
            "avg_latency_ms": round(sum(latencies) / len(latencies)) if latencies else 0,
            "mcp_usage_rate": round(mcp_calls / total, 3) if total > 0 else 0,
            "hitl_rate": round(hitl_count / total, 3) if total > 0 else 0,
            "top_sources": sorted(sources_count.items(), key=lambda x: x[1], reverse=True)[:5]
        })
    
    except Exception as e:
        print(f"[API] Error calculating stats: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/test-questions', methods=['GET'])
def test_questions():
    """Get list of test questions"""
    try:
        with open('data/test_questions.json', 'r', encoding='utf-8') as f:
            questions = json.load(f)
        
        return jsonify({
            "success": True,
            "questions": [
                {"id": q.get("id"), "question": q.get("question")}
                for q in questions
            ],
            "total": len(questions)
        })
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/version', methods=['GET'])
def version():
    """Get API version and info"""
    return jsonify({
        "app": "Multi-Agent Orchestration Demo",
        "lab": "Day 09",
        "version": "1.0",
        "date": "2026-04-14",
        "endpoints": {
            "/": "Serve demo.html",
            "/api/health": "Health check",
            "/api/query": "POST - Run query",
            "/api/traces": "GET - List all traces",
            "/api/trace/<id>": "GET - Get trace by ID",
            "/api/stats": "GET - System statistics",
            "/api/test-questions": "GET - List test questions",
            "/api/version": "GET - API info"
        }
    })

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "success": False,
        "error": "Endpoint not found"
    }), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({
        "success": False,
        "error": "Internal server error"
    }), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("🚀 Multi-Agent Orchestration Demo - Flask Server")
    print("="*60)
    print(f"📍 Server: http://{args.host}:{args.port}")
    print(f"🌐 Demo:   http://localhost:{args.port}")
    print(f"📚 API:    http://localhost:{args.port}/api/version")
    print("="*60 + "\n")
    
    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug,
        use_reloader=False
    )
