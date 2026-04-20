# 🤖 Dave Agent

A multi-agent AI framework where agents collaborate as a team to autonomously complete complex tasks.

## Features

- **Multi-Agent Collaboration** — Researcher, Writer, and Reviewer agents work together in a pipeline
- **Plugin System** — Drop a new agent folder and it auto-registers, or use `/add_agent` to let the LLM generate one
- **Async Task Queue** — Queue tasks and let agents work while you sleep
- **Memory System** — Short-term, long-term, and shared memory for inter-agent communication
- **Claude & OpenAI Support** — Choose your preferred LLM provider

## Quick Start (AWS EC2 Ubuntu)

### Option 1: One-liner Install

```bash
curl -fsSL https://raw.githubusercontent.com/johnjeontk/my-agent-framework/main/install.sh | bash
```

### Option 2: Git Clone

```bash
git clone https://github.com/johnjeontk/my-agent-framework.git
cd my-agent-framework
chmod +x deploy.sh
./deploy.sh
```

`deploy.sh` automatically handles: Python install → virtual environment → packages → API key setup → systemd service registration.

### Option 3: Manual Install

```bash
git clone https://github.com/johnjeontk/my-agent-framework.git
cd my-agent-framework
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config/settings.example.yaml config/settings.yaml
# Edit config/settings.yaml and set your api_key
python -m gateway.server
```

## Usage

```
You > Write a 3-page report on the latest AI education software

📋 Execution plan:
  1. Researcher Agent → Search the web for latest info
  2. Writer Agent → Draft a 3-page report
  3. Reviewer Agent → Review and finalize

🔍 Phase 1: Researcher Agent...
✍️  Phase 2: Writer Agent...
📝 Phase 3: Reviewer Agent...

✅ Done! workspace/reports/AI_education_software_final.md
```

## Commands

| Command | Description |
|---------|-------------|
| `/agents` | List registered agents |
| `/add_agent <description>` | Auto-generate a new agent with LLM |
| `/status` | View task queue status |
| `/memory` | View memory status |
| `/files` | List generated files |
| `/help` | Help |

## Adding Agents

### Method 1: Auto-generate via command

```
You > /add_agent A translator agent that specializes in English-Korean translation
✅ New agent created! agents/translator/agent.py
```

### Method 2: Create manually

Add a new folder under `agents/` with an `agent.py` file — it will be auto-detected on restart:

```python
# agents/my_agent/agent.py
from agents import BaseAgent
from tools.llm_client import LLMClient
from memory import Memory

class MyAgent(BaseAgent):
    def __init__(self, llm, memory, **kwargs):
        super().__init__(
            name="🎯 My Agent",
            role="Describe what this agent does",
            llm=llm, memory=memory,
        )
        self.system_prompt = "You are ..."

    def execute(self, task_description: str) -> str:
        return self.think(task_description)
```

## Project Structure

```
my-agent-framework/
├── gateway/server.py         ← CLI entry point
├── orchestrator/             ← Agent coordinator
├── plugin_registry.py        ← Auto-discovery system
├── agents/
│   ├── researcher/agent.py   ← 🔍 Web search
│   ├── writer/agent.py       ← ✍️  Document writing
│   ├── reviewer/agent.py     ← 📝 Document review
│   └── (new_folder)/agent.py ← Auto-detected!
├── tools/
│   ├── llm_client.py         ← LLM API calls
│   ├── web_search.py         ← Web search
│   └── file_manager.py       ← File management
├── memory/                   ← Memory system
├── task_queue/               ← Task queue
├── deploy.sh                 ← EC2 one-click deploy
└── install.sh                ← One-liner install
```

## Environment Variables (Optional)

```bash
export AGENT_API_KEY=sk-ant-...
export AGENT_PROVIDER=anthropic           # or "openai"
export AGENT_MODEL=claude-sonnet-4-20250514
```

## License

MIT License
