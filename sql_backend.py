import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

def prompt_to_sql(user_prompt):
    system_prompt = (
        "You are a professional SQL generator.\n"
        "Convert the user request into valid SQL.\n"
        "Return ONLY the SQL query.\n\n"
        f"User request: {user_prompt}\nSQL:"
    )

    payload = {
        "model": "sqlcoder",
        "prompt": system_prompt,
        "stream": False
    }

    response = requests.post(OLLAMA_URL, json=payload)
    response.raise_for_status()

    return response.json()["response"].strip()
