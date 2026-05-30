import os
import time
from openai import OpenAI

LLM_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
LLM_MODEL = "glm-4-flash"
LLM_API_KEY = os.getenv("ZHIPU_API_KEY", "your-api-key-here")


def get_client():
    return OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> dict:
    """调用LLM，返回 {content, tokens, duration}"""
    client = get_client()
    start = time.time()

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=temperature,
    )

    duration = round(time.time() - start, 2)
    content = response.choices[0].message.content
    tokens = response.usage.total_tokens if response.usage else 0

    return {"content": content, "tokens": tokens, "duration": duration}
