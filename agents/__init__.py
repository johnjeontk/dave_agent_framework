"""
Base Agent — Parent class for all agents.
To create a new agent, inherit from this class and implement execute().
"""
from tools.llm_client import LLMClient
from memory import Memory


class BaseAgent:
    """Base class that all agents inherit from."""

    def __init__(self, name: str, role: str, llm: LLMClient, memory: Memory):
        self.name = name
        self.role = role
        self.llm = llm
        self.memory = memory
        self.system_prompt = ""

    def think(self, prompt: str) -> str:
        """Ask the LLM to process a prompt with context."""
        context = self.memory.get_context_string(n=5)
        full_prompt = f"Previous context:\n{context}\n\nCurrent request:\n{prompt}" if context else prompt
        response = self.llm.ask(prompt=full_prompt, system_prompt=self.system_prompt)
        self.memory.remember(role=self.name, content=response, metadata={"type": "response"})
        return response

    def execute(self, task_description: str) -> str:
        """Execute a task. Each agent must override this method."""
        raise NotImplementedError("Each agent must implement execute()")

    def log(self, message: str):
        print(f"  [{self.name}] {message}")
