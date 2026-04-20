"""
LLM Client — Calls Claude or OpenAI API.
This is the ONLY point where AI enters the system.
Everything else is static code.
"""
import anthropic
import openai


class LLMClient:
    """Client for calling LLM APIs."""

    def __init__(self, provider: str, api_key: str, model: str):
        self.provider = provider
        self.api_key = api_key
        self.model = model

        if provider == "anthropic":
            self.client = anthropic.Anthropic(api_key=api_key)
        elif provider == "openai":
            self.client = openai.OpenAI(api_key=api_key)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def ask(self, prompt: str, system_prompt: str = "", max_tokens: int = 4096) -> str:
        """Send a prompt to the LLM and return the response."""
        try:
            if self.provider == "anthropic":
                return self._ask_anthropic(prompt, system_prompt, max_tokens)
            elif self.provider == "openai":
                return self._ask_openai(prompt, system_prompt, max_tokens)
        except Exception as e:
            return f"[LLM Error] {str(e)}"

    def _ask_anthropic(self, prompt, system_prompt, max_tokens):
        messages = [{"role": "user", "content": prompt}]
        kwargs = {"model": self.model, "max_tokens": max_tokens, "messages": messages}
        if system_prompt:
            kwargs["system"] = system_prompt
        response = self.client.messages.create(**kwargs)
        return response.content[0].text

    def _ask_openai(self, prompt, system_prompt, max_tokens):
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, max_tokens=max_tokens,
        )
        return response.choices[0].message.content
