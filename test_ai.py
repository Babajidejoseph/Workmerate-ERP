import os
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv(override=True)

client = OpenAI(
    base_url="http://app.ai-grid.io:4000/v1",
    api_key=os.environ.get("OPENAI_API_KEY")
)

try:
    print("Testing connection to AI Proxy...")
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": "hello"}],
        max_tokens=10
    )
    print("Success!")
    print(f"Response: {response.choices[0].message.content}")
except Exception as e:
    print(f"FAILED: {e}")
