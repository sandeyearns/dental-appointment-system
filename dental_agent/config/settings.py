# This file, Keeps the AI model choices in one place: which provider (Groq or Ollama), 
#           which model, and how creative it should be.

import os
from dotenv import load_dotenv


load_dotenv()


LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")   # groq | ollama
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")