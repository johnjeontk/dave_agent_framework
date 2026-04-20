"""
Web Server — Browser-based dashboard for Dave Agent.

Access from your browser: http://EC2_IP:8080

Run: python web_server.py
"""
import sys
import os
import json
import threading
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from config import load_config
from tools.llm_client import LLMClient
from tools.file_manager import FileManager
from memory import Memory
from task_queue import TaskQueue
from plugin_registry import PluginRegistry

app = Flask(__name__, static_folder="web", static_url_path="")
CORS(app)

# ── Globals (initialized in main) ──────────────────
orchestrator = None
config = None


# ── Pages ──────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("web", "index.html")


# ── API Endpoints ──────────────────────────────────

@app.route("/api/status", methods=["GET"])
def api_status():
    """System status overview."""
    agents = orchestrator.registry.list_agents() if orchestrator else []
    tasks = orchestrator.task_queue.get_all_tasks() if orchestrator else []
    memory_keys = orchestrator.memory.list_long_term_keys() if orchestrator else []

    return jsonify({
        "status": "running" if orchestrator else "not_configured",
        "agents": agents,
        "tasks": tasks,
        "memory": orchestrator.memory.get_memory_stats() if orchestrator else {
            "stored_memories": 0, "daily_logs": 0,
            "short_term": 0, "shared": 0, "profile_exists": False,
        },
        "config": {
            "provider": config["llm"]["provider"] if config else None,
            "model": config["llm"]["model"] if config else None,
            "api_key_set": config["llm"]["api_key"] != "YOUR_API_KEY_HERE" if config else False,
        },
    })


@app.route("/api/config", methods=["GET"])
def api_get_config():
    """Get current configuration (without API key)."""
    if not config:
        return jsonify({"error": "No configuration found"}), 404
    safe_config = {
        "provider": config["llm"]["provider"],
        "model": config["llm"]["model"],
        "api_key_set": config["llm"]["api_key"] != "YOUR_API_KEY_HERE",
    }
    return jsonify(safe_config)


@app.route("/api/config", methods=["POST"])
def api_save_config():
    """Save configuration (API key, provider, model)."""
    global config, orchestrator
    data = request.json

    provider = data.get("provider", "anthropic")
    api_key = data.get("api_key", "")
    model = data.get("model", "")

    if not api_key:
        return jsonify({"error": "API key is required"}), 400

    if not model:
        model = "claude-sonnet-4-20250514" if provider == "anthropic" else "gpt-4o"

    # Save to settings.yaml
    import yaml
    new_config = {
        "llm": {"provider": provider, "api_key": api_key, "model": model},
        "workspace": {"base_dir": "./workspace", "reports_dir": "./workspace/reports", "data_dir": "./workspace/data"},
        "agents": {
            "researcher": {"enabled": True, "description": "Web search and information gathering", "max_search_results": 10},
            "writer": {"enabled": True, "description": "Document writing", "default_language": "en"},
            "reviewer": {"enabled": True, "description": "Document review and quality control"},
        },
        "task_queue": {"max_concurrent_tasks": 3, "check_interval_seconds": 5},
        "logging": {"level": "INFO", "file": "./logs/agent.log"},
    }

    with open("config/settings.yaml", "w") as f:
        yaml.dump(new_config, f, default_flow_style=False)

    config = new_config

    # Reinitialize orchestrator
    try:
        llm = LLMClient(provider=provider, api_key=api_key, model=model)
        workspace = "./workspace"
        os.makedirs(workspace, exist_ok=True)
        os.makedirs(os.path.join(workspace, "reports"), exist_ok=True)

        from orchestrator import Orchestrator
        orchestrator = Orchestrator(llm=llm, workspace_dir=workspace)
        return jsonify({"success": True, "message": "Configuration saved and system initialized!"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/agents", methods=["GET"])
def api_agents():
    """List all registered agents."""
    if not orchestrator:
        return jsonify({"error": "System not configured"}), 503
    return jsonify(orchestrator.registry.list_agents())


@app.route("/api/agents/add", methods=["POST"])
def api_add_agent():
    """Create a new agent via LLM."""
    if not orchestrator:
        return jsonify({"error": "System not configured"}), 503
    data = request.json
    description = data.get("description", "")
    if not description:
        return jsonify({"error": "Description is required"}), 400
    try:
        result = orchestrator.add_agent_via_llm(description)
        agents = orchestrator.registry.list_agents()
        return jsonify({"success": True, "message": result, "agents": agents})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/task", methods=["POST"])
def api_run_task():
    """Submit a task for the agent pipeline."""
    if not orchestrator:
        return jsonify({"error": "System not configured. Please set your API key first."}), 503
    data = request.json
    task_text = data.get("task", "")
    if not task_text:
        return jsonify({"error": "Task description is required"}), 400

    # Run in background thread
    def run():
        orchestrator.process_request(task_text)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()

    return jsonify({"success": True, "message": f"Task submitted: {task_text}"})


@app.route("/api/tasks", methods=["GET"])
def api_tasks():
    """List all tasks."""
    if not orchestrator:
        return jsonify([])
    return jsonify(orchestrator.task_queue.get_all_tasks())


@app.route("/api/files", methods=["GET"])
def api_files():
    """List generated files."""
    if not orchestrator:
        return jsonify([])
    fm = FileManager(base_dir=orchestrator.workspace_dir)
    files = fm.list_files()
    result = []
    for f in files:
        info = fm.get_file_info(f)
        result.append({"name": f, "size": info.get("size_bytes", 0), "modified": info.get("modified", "")})
    return jsonify(result)


@app.route("/api/files/<path:filepath>", methods=["GET"])
def api_file_content(filepath):
    """Read a file's content."""
    if not orchestrator:
        return jsonify({"error": "System not configured"}), 503
    fm = FileManager(base_dir=orchestrator.workspace_dir)
    content = fm.read_file(filepath)
    return jsonify({"filename": filepath, "content": content})


@app.route("/api/download/<path:filepath>", methods=["GET"])
def api_download_file(filepath):
    """Download a file (especially .docx)."""
    if not orchestrator:
        return jsonify({"error": "System not configured"}), 503
    from flask import send_from_directory
    return send_from_directory(
        orchestrator.workspace_dir, filepath, as_attachment=True
    )


# ── Main ───────────────────────────────────────────

def main():
    global config, orchestrator

    print("""
╔══════════════════════════════════════════════════════╗
║                                                      ║
║   🤖 Dave Agent — AI Research Assistant                ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
    """)

    os.makedirs("workspace/reports", exist_ok=True)
    os.makedirs("workspace/data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    # Try to load existing config
    try:
        config = load_config()
        api_key = config["llm"]["api_key"]

        if api_key != "YOUR_API_KEY_HERE":
            print("✅ Config loaded. Initializing agents...")
            llm = LLMClient(
                provider=config["llm"]["provider"],
                api_key=api_key,
                model=config["llm"]["model"],
            )
            from orchestrator import Orchestrator
            orchestrator = Orchestrator(llm=llm, workspace_dir="./workspace")
            print("✅ Agents ready!")
        else:
            print("⚠️  API key not set. Configure via web dashboard.")
    except Exception as e:
        print(f"⚠️  Config not found or invalid: {e}")
        print("   Configure via web dashboard.")

    port = int(os.environ.get("PORT", 8080))
    print(f"\n🌐 Web dashboard: http://0.0.0.0:{port}")
    print(f"   Open in your browser: http://<YOUR_EC2_IP>:{port}\n")

    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
