from google import genai
from google.genai.types import HttpOptions

client = genai.Client(
    vertexai=True,
    project="aura-safety-agent",
    location="us-central1",
    http_options=HttpOptions(api_version="v1")
)

response = client.models.generate_content(
    model="gemini-2.0-flash",
    contents="Explain in one sentence what a safety monitoring AI system does."
)

print(response.text)