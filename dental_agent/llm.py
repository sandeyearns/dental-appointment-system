

from dental_agent.config.settings import LLM_PROVIDER, MODEL_NAME, TEMPERATURE, OLLAMA_BASE_URL

def get_llm():

    if LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        return  ChatOllama(model=MODEL_NAME, temperature=TEMPERATURE, base_url=OLLAMA_BASE_URL)
    from langchain_groq import ChatGroq   # reads GROQ_API_KEY from .env
    return ChatGroq(model=MODEL_NAME, temperature=TEMPERATURE, max_retries=4)
    