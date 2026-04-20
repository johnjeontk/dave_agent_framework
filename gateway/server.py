"""
Gateway Server — Main entry point for the framework.
Users interact via CLI, and the orchestrator coordinates agents.

Run: python -m gateway.server
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import load_config
from tools.llm_client import LLMClient
from orchestrator import Orchestrator


BANNER = """
╔══════════════════════════════════════════════════════╗
║                                                      ║
║        🎓 Dave Agent v0.3                             ║
║        AI-Powered Research & Report Assistant         ║
║        Education • Policy • AI                       ║
║                                                      ║
║   Commands:                                          ║
║     - Type any task to get started                   ║
║     - /agents      : List registered agents          ║
║     - /add_agent   : Create a new agent with LLM     ║
║     - /status      : View task queue                 ║
║     - /memory      : View memory status              ║
║     - /files       : List generated files            ║
║     - /help        : Help                            ║
║     - /quit        : Exit                            ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
"""


def main():
    print(BANNER)

    try:
        config = load_config()
    except FileNotFoundError:
        print("❌ config/settings.yaml not found!")
        print("   Create it from the example:")
        print("   cp config/settings.example.yaml config/settings.yaml")
        return

    api_key = config["llm"]["api_key"]
    if api_key == "YOUR_API_KEY_HERE":
        print("❌ API key not configured!")
        print("   Edit config/settings.yaml and set your api_key, or")
        print("   set the AGENT_API_KEY environment variable.")
        print()
        print("   Example: export AGENT_API_KEY=sk-ant-...")
        return

    llm = LLMClient(
        provider=config["llm"]["provider"],
        api_key=api_key,
        model=config["llm"]["model"],
    )

    workspace = config.get("workspace", {}).get("base_dir", "./workspace")
    os.makedirs(workspace, exist_ok=True)
    os.makedirs(os.path.join(workspace, "reports"), exist_ok=True)
    os.makedirs(os.path.join(workspace, "data"), exist_ok=True)

    orchestrator = Orchestrator(llm=llm, workspace_dir=workspace)
    print("✅ System ready! Enter a task.\n")

    while True:
        try:
            user_input = input("\n🧑 > ").strip()
            if not user_input:
                continue
            if user_input.startswith("/"):
                handle_command(user_input, orchestrator)
                continue
            orchestrator.process_request(user_input)
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")


def handle_command(command: str, orchestrator: Orchestrator):
    """Handle slash commands."""

    if command in ("/quit", "/exit"):
        print("👋 Goodbye!")
        sys.exit(0)

    elif command == "/agents":
        orchestrator.registry.print_agents()

    elif command.startswith("/add_agent"):
        description = command.replace("/add_agent", "").strip()
        if not description:
            print("\n🛠️  Let's create a new agent!")
            description = input("Describe the agent you want to create: ").strip()
        if not description:
            print("❌ Please provide a description.")
        else:
            print(f"\n🔧 Creating '{description}' agent...\n")
            result = orchestrator.add_agent_via_llm(description)
            print(result)

    elif command == "/status":
        tasks = orchestrator.task_queue.get_all_tasks()
        if not tasks:
            print("📋 No tasks in queue.")
        else:
            print(f"\n📋 Tasks ({len(tasks)}):")
            for t in tasks:
                emoji = {"pending": "⏳", "running": "🔄", "completed": "✅", "failed": "❌"}.get(t["status"], "❓")
                print(f"  {emoji} [{t['id']}] {t['description']} — {t['status']}")

    elif command == "/memory":
        keys = orchestrator.memory.list_long_term_keys()
        print(f"\n🧠 Memory Status:")
        print(f"  Short-term: {len(orchestrator.memory.short_term)} entries")
        print(f"  Shared:     {len(orchestrator.memory.shared)} entries")
        print(f"  Long-term:  {len(keys)} entries")
        for k in keys:
            print(f"    - {k}")

    elif command == "/files":
        from tools.file_manager import FileManager
        fm = FileManager(base_dir=orchestrator.workspace_dir)
        files = fm.list_files()
        if not files:
            print("📂 No files generated yet.")
        else:
            print(f"\n📂 Files ({len(files)}):")
            for f in files:
                print(f"  📄 {f}")

    elif command == "/help":
        print("""
🔧 Available Commands:
  /agents     — List registered agents
  /add_agent  — Create a new agent with LLM
  /status     — View task queue status
  /memory     — View memory status
  /files      — List generated files
  /help       — This help message
  /quit       — Exit the program

💡 Example Tasks:
  "Write a 3-page report on the latest AI education software"
  "Research and summarize cloud computing trends for 2026"
  "Create a cybersecurity threat analysis report"

🔌 Adding Agents:
  /add_agent A translator specializing in English-Korean
  /add_agent A developer agent that writes and debugs code
  /add_agent A data analyst that creates charts and insights
        """)

    else:
        print(f"❓ Unknown command: {command}")
        print("   Type /help for available commands.")


if __name__ == "__main__":
    main()
