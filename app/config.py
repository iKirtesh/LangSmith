import os
from pathlib import Path
from dotenv import load_dotenv, set_key

# Define path to .env file in the root of the project
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

def load_all_config():
    """Loads env variables from .env if it exists, and sets defaults."""
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=True)
    else:
        # Create empty .env if it doesn't exist
        ENV_PATH.touch()

    # Load defaults / get current
    return {
        "LANGCHAIN_TRACING_V2": os.environ.get("LANGCHAIN_TRACING_V2", "false"),
        "LANGCHAIN_ENDPOINT": os.environ.get("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"),
        "LANGCHAIN_API_KEY": os.environ.get("LANGCHAIN_API_KEY", ""),
        "LANGCHAIN_PROJECT": os.environ.get("LANGCHAIN_PROJECT", "langsmith-showcase"),
        "GOOGLE_API_KEY": os.environ.get("GOOGLE_API_KEY", ""),
        "OPENAI_API_KEY": os.environ.get("OPENAI_API_KEY", "")
    }

def update_config(updates: dict):
    """Updates .env file and current runtime os.environ."""
    if not ENV_PATH.exists():
        ENV_PATH.touch()

    for key, value in updates.items():
        if value is None:
            value = ""
        # Write to .env file
        set_key(str(ENV_PATH), key, str(value))
        # Update current runtime environment
        os.environ[key] = str(value)

    # Ensure LangChain library sees tracing toggles
    if "LANGCHAIN_TRACING_V2" in updates:
        os.environ["LANGCHAIN_TRACING_V2"] = str(updates["LANGCHAIN_TRACING_V2"])
        
    return load_all_config()
