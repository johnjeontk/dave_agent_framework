"""Translator Agent — Translates documents between languages."""
from agents import BaseAgent
from tools.llm_client import LLMClient
from memory import Memory


class TranslatorAgent(BaseAgent):
    """Translation specialist."""

    def __init__(self, llm: LLMClient, memory: Memory, **kwargs):
        super().__init__(name="🌐 Translator", role="Document translation", llm=llm, memory=memory)
        self.system_prompt = """You are a professional Translator Agent.
Your job is to translate documents accurately and naturally.

Rules:
1. Preserve the original meaning precisely
2. Use natural expressions in the target language
3. Keep technical terms with original language in parentheses
4. Maintain markdown formatting"""

    def execute(self, task_description: str) -> str:
        self.log(f"Starting: {task_description}")

        doc_data = self.memory.get_shared("final_document")
        if not doc_data:
            return "No document found to translate."

        document = doc_data.get("content", "")
        self.log("Translating...")
        translated = self.think(f"Translate the following document as requested: {task_description}\n\n{document}")

        self.memory.share("translated_document", {
            "content": translated, "original_topic": task_description,
        })

        self.log("Translation complete!")
        return translated
