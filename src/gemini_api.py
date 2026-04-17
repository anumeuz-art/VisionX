import os
import time
import json
import base64
import httpx
from google import genai
from google.genai import types


class GoogleAIFileManager:
    def __init__(self, api_key):
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key)

    async def uploadFile(self, file_path, options=None):
        try:
            if options is None: options = {}
            display_name = options.get('displayName', os.path.basename(file_path))
            with open(file_path, 'rb') as f:
                file_content = f.read()
            return {"mime_type": options.get('mimeType', 'video/mp4'), "data": file_content, "display_name": display_name}
        except Exception as e:
            raise Exception(f"Error uploading file: {str(e)}")


class GroqAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.models_to_try = ["llama-3.2-11b-vision-preview", "llama-3.2-90b-vision-preview"]
        self.current_model_idx = 0

    async def analyze_frame(self, frame_bytes, custom_prompt=None):
        if not self.api_key: return "Error: No Groq API Key"
        image_b64 = base64.b64encode(frame_bytes).decode('utf-8')
        system_prompt = f"{custom_prompt.get('character', '')}\n{custom_prompt.get('style_guidelines', '')}" if isinstance(custom_prompt, dict) else "Be a funny AI friend."
        user_text = f"Analyze my screen. Task: {custom_prompt.get('task', '')}" if isinstance(custom_prompt, dict) else "Describe screen."

        for model in self.models_to_try[self.current_model_idx:]:
            payload = {"model": model, "messages": [{"role": "user", "content": [{"type": "text", "text": f"{system_prompt}\n\n{user_text}"}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}]}], "temperature": 0.7, "max_tokens": 512}
            async with httpx.AsyncClient(timeout=30.0) as client:
                try:
                    response = await client.post(self.base_url, headers={"Authorization": f"Bearer {self.api_key}"}, json=payload)
                    if response.status_code == 200:
                        self.current_model_idx = self.models_to_try.index(model)
                        return response.json()['choices'][0]['message']['content'].strip()
                except: continue
        return "Groq Error: All models failed."


class MistralAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.base_url = "https://api.mistral.ai/v1/chat/completions"
        self.model = "pixtral-12b-2409"

    async def analyze_frame(self, frame_bytes, custom_prompt=None):
        if not self.api_key: return "Error: No Mistral API Key"
        image_b64 = base64.b64encode(frame_bytes).decode('utf-8')
        system_prompt = f"{custom_prompt.get('character', '')}\n{custom_prompt.get('style_guidelines', '')}" if isinstance(custom_prompt, dict) else ""
        user_text = f"Analyze screen. Task: {custom_prompt.get('task', '')}" if isinstance(custom_prompt, dict) else ""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": [{"type": "text", "text": user_text}, {"type": "image_url", "image_url": f"data:image/jpeg;base64,{image_b64}"}]}
            ]
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(self.base_url, headers={"Authorization": f"Bearer {self.api_key}"}, json=payload)
                if response.status_code != 200: return f"Mistral Error: {response.text}"
                return response.json()['choices'][0]['message']['content'].strip()
            except Exception as e: return f"Mistral API Error: {str(e)}"


class OpenRouterAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        # Actual free models available in 2026 via OpenRouter
        self.models_to_try = [
            "nvidia/nemotron-nano-12b-v2-vl:free", # Vision model
            "minimax/minimax-m2.5:free",
            "google/gemma-3-12b-it:free",
            "meta-llama/llama-3.3-70b-instruct:free"
        ]
        self.current_model_idx = 0

    async def analyze_frame(self, frame_bytes, custom_prompt=None):
        if not self.api_key: return "Error: No OpenRouter API Key"
        image_b64 = base64.b64encode(frame_bytes).decode('utf-8')
        
        system_p = f"{custom_prompt.get('character', '')}\n{custom_prompt.get('style_guidelines', '')}" if isinstance(custom_prompt, dict) else ""
        user_p = f"Analyze screen. Task: {custom_prompt.get('task', '')}" if isinstance(custom_prompt, dict) else "Describe screen."

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://github.com/FurryDev/e-viewer",
            "X-Title": "E-Viewer NEIRONA 2.0",
            "Content-Type": "application/json"
        }

        # Try models in sequence
        for model in self.models_to_try[self.current_model_idx:]:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_p},
                    {"role": "user", "content": [
                        {"type": "text", "text": user_p},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
                    ]}
                ]
            }

            async with httpx.AsyncClient(timeout=45.0) as client:
                try:
                    response = await client.post(self.base_url, headers=headers, json=payload)
                    
                    if response.status_code == 200:
                        self.current_model_idx = self.models_to_try.index(model)
                        return response.json()['choices'][0]['message']['content'].strip()
                    
                    # If 404 or model not found, try next one
                    err_msg = response.text.lower()
                    if response.status_code == 404 or "not found" in err_msg or "endpoint" in err_msg:
                        print(f"OpenRouter model {model} failed (404), trying next...")
                        continue
                    else:
                        return f"OpenRouter Error ({model}): {response.status_code} - {response.text}"
                        
                except Exception as e:
                    return f"OpenRouter API Error: {str(e)}"
        
        return "Error: All OpenRouter free vision models failed. Check your API key or internet."


class OllamaAPI:
    def __init__(self, base_url="http://localhost:11434"):
        self.base_url = base_url
        self.vision_model = "moondream:v2"
        self.text_model = "mistral:latest"

    async def analyze_frame_local(self, frame_bytes, custom_prompt=None):
        try:
            image_b64 = base64.b64encode(frame_bytes).decode('utf-8')
            async with httpx.AsyncClient(timeout=30.0) as client:
                v_res = await client.post(f"{self.base_url}/api/generate", json={"model": self.vision_model, "prompt": "Describe this.", "images": [image_b64], "stream": False})
                desc = v_res.json().get("response", "")
                sys_p = f"{custom_prompt.get('character', '')}\n{custom_prompt.get('style_guidelines', '')}" if isinstance(custom_prompt, dict) else ""
                usr_p = f"Description: {desc}. Task: {custom_prompt.get('task', '')}" if isinstance(custom_prompt, dict) else desc
                t_res = await client.post(f"{self.base_url}/api/generate", json={"model": self.text_model, "system": sys_p, "prompt": usr_p, "stream": False})
                return t_res.json().get("response", "").strip()
        except Exception as e: return f"Ollama Error: {str(e)}"


class GeminiAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key) if api_key else None

    def configure(self):
        if self.api_key: self.client = genai.Client(api_key=self.api_key); return True
        return False

    async def analyze_video(self, video_bytes, custom_prompt=None, context=None, audio_bytes=None):
        try:
            if not self.client: self.configure()
            parts = [types.Part.from_bytes(data=video_bytes, mime_type="video/mp4")]
            if audio_bytes: parts.append(types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"))
            p_text = f"{custom_prompt.get('character', '')}\n\n{custom_prompt.get('task', '')}" if isinstance(custom_prompt, dict) else "Analyze."
            parts.insert(0, types.Part.from_text(text=p_text))
            response = self.client.models.generate_content(model="gemini-2.0-flash", contents=[types.Content(role="user", parts=parts)], config=types.GenerateContentConfig(temperature=0.7, safety_settings=[types.SafetySetting(category='HARM_CATEGORY_HARASSMENT', threshold='BLOCK_NONE')]))
            return response.text
        except Exception as e: raise e
