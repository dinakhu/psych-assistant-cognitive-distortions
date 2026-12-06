# agents.py — четыре агента
import json
import requests
from tools import TOOLS, lookup_glossary, read_notes
from rag_engine import search_documents as rag_search # Импортируем RAG

OLLAMA_URL = "http://localhost:11434/api/chat"

def _call_model(messages, model, tools=None):
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2}
    }
    if tools:
        payload["tools"] = tools
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        raise ConnectionError("Ollama не запущена.")
    except requests.exceptions.HTTPError as e:
        raise e

def answer_agent(question: str, model: str) -> dict:
    # ОБНОВЛЕННЫЙ ПРОМПТ (теперь знает про RAG)
    system_prompt = {
        "role": "system",
        "content": "Ты — эмпатичный ассистент психолога. Отвечай на вопросы. Сначала используй lookup_glossary для терминов. Если термина нет, или нужен глубокий ответ, используй search_documents для поиска в научных статьях. Опирайся только на найденные факты."
    }
    messages = [system_prompt, {"role": "user", "content": question}]
    steps = []
    for i in range(5):
        data = _call_model(messages, model, TOOLS)
        msg = data.get("message", {})
        content = msg.get("content") or ""
        tool_calls = msg.get("tool_calls", [])
        steps.append({"step": i+1, "tool_calls": [], "assistant_content": content})
        if not tool_calls:
            return {"answer": content, "steps": steps}
        messages.append(msg)
        for tc in tool_calls:
            fn_name = tc["function"]["name"]
            args = tc["function"]["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            
            # Обработка вызовов инструментов
            if fn_name == "lookup_glossary":
                result = lookup_glossary(args.get("term", ""))
            elif fn_name == "read_notes":
                result = read_notes(args.get("topic", ""))
            elif fn_name == "search_documents":
                result = rag_search(args.get("query", ""))
            else:
                result = "Неизвестный инструмент."
                
            steps[-1]["tool_calls"].append({"name": fn_name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_name": fn_name, "content": result})
    return {"answer": "Ответчик не смог обработать запрос за 5 шагов.", "steps": steps}

# ... (остальные функции critic_agent, corrector_agent, judge_agent оставьте без изменений, 
# но если вы копируете целиком, вот они:)

def critic_agent(question: str, answer: str, model: str) -> str:
    system_prompt = {
        "role": "system",
        "content": "Ты — строгий критик. Найди ошибки, галлюцинации и слишком категоричные советы в ответе про выгорание. Сверяй определения терминов с глоссарием, используя инструмент lookup_glossary. Если проблем нет, напиши «Проблем не найдено»."
    }
    messages = [system_prompt, {"role": "user", "content": f"Вопрос: {question}\n\nОтвет: {answer}"}]
    for i in range(3):
        data = _call_model(messages, model, [TOOLS[0]])
        msg = data.get("message", {})
        content = msg.get("content") or ""
        if not msg.get("tool_calls"):
            return content
        messages.append(msg)
        for tc in msg["tool_calls"]:
            args = tc["function"]["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            result = lookup_glossary(args.get("term", ""))
            messages.append({"role": "tool", "tool_name": "lookup_glossary", "content": result})
    return content or "Проблем не найдено"

def corrector_agent(question: str, answer: str, critique: str, model: str) -> str:
    if "Проблем не найдено" in critique:
        return answer
    system_prompt = {
        "role": "system",
        "content": "Ты — корректор. Перепиши ответ, сделав его более мягким, поддерживающим и понятным для человека с признаками выгорания. Устрани замечания критика. Не добавляй новых фактов."
    }
    messages = [system_prompt, {"role": "user", "content": f"Вопрос: {question}\n\nИсходный ответ: {answer}\n\nЗамечания: {critique}"}]
    data = _call_model(messages, model)
    return data.get("message", {}).get("content") or answer

def judge_agent(question: str, answer: str, final_answer: str, model: str) -> dict:
    system_prompt = {
        "role": "system",
        "content": "Ты — судья. Оцени, насколько итоговый ответ лучше исходного, по шкале от 1 до 10. Верни ТОЛЬКО JSON: {\"score\": int, \"reason\": \"str\"}."
    }
    messages = [system_prompt, {"role": "user", "content": f"Вопрос: {question}\nИсходный: {answer}\nИтоговый: {final_answer}"}]
    try:
        data = _call_model(messages, model)
        content = data.get("message", {}).get("content", "").strip()
        if content.startswith("```json"): content = content[7:]
        if content.startswith("```"): content = content[3:]
        if content.endswith("```"): content = content[:-3]
        content = content.strip()
        result = json.loads(content)
        return {"score": int(result.get("score", 0)), "reason": result.get("reason", "")}
    except Exception:
        return {"score": 0, "reason": f"Ошибка чтения JSON."}