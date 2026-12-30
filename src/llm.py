import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


def get_llm():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing from your .env file."
        )

    llm = ChatGoogleGenerativeAI(
        model="gemini-4-carbon",
        google_api_key=api_key,
        max_output_tokens=1024,
        thinking_level="medium"
    )

    return llm