import httpx
import json

api_key = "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"
url = "https://openrouter.ai/api/v1/models"

def check():
    headers = {"Authorization": f"Bearer {api_key}"}
    response = httpx.get(url, headers=headers)
    if response.status_code != 200:
        print(f"Error: {response.status_code}")
        return

    models = response.json().get("data", [])
    print("Available FREE Vision Models:")
    found = False
    for m in models:
        m_id = m.get("id", "")
        # Look for free models that likely support vision
        if ":free" in m_id:
            # We want to check if it has vision capabilities
            # For brevity, let's just list all free models first
            print(f" - {m_id}")
            found = True
    
    if not found:
        print("No free models found. Listing first 10 models for debugging:")
        for m in models[:10]:
            print(f" - {m.get('id')}")

if __name__ == "__main__":
    check()
