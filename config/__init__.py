"""Configuration file loader."""
import yaml
import os

def load_config(path="config/settings.yaml"):
    """Read YAML config file and return as dictionary."""
    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Allow env var override for API key
    env_key = os.environ.get("AGENT_API_KEY")
    if env_key:
        config["llm"]["api_key"] = env_key

    return config
