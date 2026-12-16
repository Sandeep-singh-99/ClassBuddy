import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

load_dotenv()


def build_resilient_chat_model(
    *,
    temperature: float = 0.3,
    timeout: int = 45,
    max_retries: int = 2,
    max_output_tokens: int = 3000,
):
    """
    Build a chat model with runtime provider fallback (Gemini -> Groq)
    via LangChain's `.with_fallbacks(...)`.
    """
    candidates = []
    if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"):
        candidates.append(
            ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                temperature=temperature,
                timeout=timeout,
                max_retries=max_retries,
                max_output_tokens=max_output_tokens,
            )
        )
    if os.getenv("GROQ_API_KEY"):
        candidates.append(
            ChatGroq(
                model="groq/compound",
                temperature=temperature,
                timeout=timeout,
                max_retries=max_retries,
                max_tokens=max_output_tokens,
            )
        )

    if not candidates:
        raise ValueError("Configure a Gemini or Groq API key for AI generation")

    primary = candidates[0]
    if len(candidates) > 1:
        return primary.with_fallbacks(candidates[1:])
    return primary
