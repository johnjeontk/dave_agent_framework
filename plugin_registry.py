"""
Plugin Registry — Automatically discovers and registers agents.

Drop a new folder with agent.py under agents/ and the system
will auto-detect it. No code changes needed!
"""
import os
import importlib
import inspect
from agents import BaseAgent
from tools.llm_client import LLMClient
from memory import Memory


class PluginRegistry:
    """Auto-discovers and manages agent plugins."""

    def __init__(self, agents_dir: str = None):
        self.agents_dir = agents_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "agents"
        )
        self.registered_agents: dict[str, type] = {}
        self.agent_instances: dict[str, BaseAgent] = {}

    def discover(self) -> dict[str, type]:
        """Scan agents/ folder and find all Agent classes."""
        self.registered_agents = {}
        if not os.path.exists(self.agents_dir):
            print(f"⚠️  Agents directory not found: {self.agents_dir}")
            return {}

        for folder_name in os.listdir(self.agents_dir):
            folder_path = os.path.join(self.agents_dir, folder_name)
            if not os.path.isdir(folder_path) or folder_name.startswith(("_", ".")):
                continue

            agent_file = os.path.join(folder_path, "agent.py")
            if not os.path.exists(agent_file):
                continue

            try:
                module = importlib.import_module(f"agents.{folder_name}.agent")
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if issubclass(obj, BaseAgent) and obj is not BaseAgent:
                        self.registered_agents[folder_name] = obj
                        break
            except Exception as e:
                print(f"⚠️  Failed to load agent [{folder_name}]: {str(e)}")

        return self.registered_agents

    def instantiate_all(self, llm: LLMClient, memory: Memory, **kwargs) -> dict[str, BaseAgent]:
        """Create instances of all discovered agents."""
        if not self.registered_agents:
            self.discover()

        self.agent_instances = {}
        for agent_name, agent_class in self.registered_agents.items():
            try:
                instance = agent_class(llm=llm, memory=memory, **kwargs)
                self.agent_instances[agent_name] = instance
            except Exception as e:
                print(f"⚠️  Failed to create agent [{agent_name}]: {str(e)}")

        return self.agent_instances

    def get_agent(self, name: str) -> BaseAgent | None:
        return self.agent_instances.get(name)

    def list_agents(self) -> list[dict]:
        return [
            {"name": name, "display_name": inst.name, "role": inst.role, "class": type(inst).__name__}
            for name, inst in self.agent_instances.items()
        ]

    def print_agents(self):
        agents = self.list_agents()
        if not agents:
            print("📭 No agents registered.")
            return
        print(f"\n🤖 Registered Agents ({len(agents)}):")
        print(f"{'─'*45}")
        for a in agents:
            print(f"  {a['display_name']}")
            print(f"    Folder: agents/{a['name']}/")
            print(f"    Role:   {a['role']}")
            print()
