import json
import os
import random

prompts_data = []
current_language = "en"

def load_prompts(language):
    global prompts_data, current_language
    current_language = language
    filename = 'prompts.json'
    
    if os.path.exists(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            prompts_data = json.load(f)

def get_all_prompts():
    return [{"title": p["title"]} for p in prompts_data]

def get_prompt_text(title, user_info=""):
    for p in prompts_data:
        if p["title"] == title:
            lang_data = p.get(current_language, p.get("en"))
            user_context = f"\n\nUSER PROFILE: {user_info}" if user_info else ""
            return f"{lang_data['character']}{user_context}\n\nTask: {lang_data['task']}"
    return ""

def get_random_prompt_text(user_info=""):
    if not prompts_data: return ""
    p = random.choice(prompts_data)
    lang_data = p.get(current_language, p.get("en"))
    user_context = f"\n\nUSER PROFILE: {user_info}" if user_info else ""
    return f"{lang_data['character']}{user_context}\n\nTask: {lang_data['task']}"
