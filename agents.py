# agents.py — четыре агента
import json
import requests
from tools import TOOLS, lookup_glossary, read_notes

OLLAMA_URL = "http://localhost:11434/api/chat"

def _call_model(messages, model, tools=None):
    """Вспомогательная функция для вызова модели."""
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
    # ПРОМПТ ОБНОВЛЕН ПОД ТЕМУ ВЫГОРАНИЯ
    system_prompt = {
        "role": "system",
        "content": "Ты — эмпатичный ассистент психолога. Если пользователь описывает ситуацию, сначала прояви поддержку. Затем объясни, какие аспекты эмоционального выгорания здесь могут быть (истощение, деперсонализация, редукция достижений). Опирайся на факты из глоссария, используя инструмент lookup_glossary. Не ставь диагнозов."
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
            if fn_name == "lookup_glossary":
                result = lookup_glossary(args.get("term", ""))
            elif fn_name == "read_notes":
                result = read_notes(args.get("topic", ""))
            else:
                result = "Неизвестный инструмент."
            steps[-1]["tool_calls"].append({"name": fn_name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_name": fn_name, "content": result})
    return {"answer": "Ответчик не смог обработать запрос за 5 шагов.", "steps": steps}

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
        "content": "Ты — корректор. Перепиши ответ, сделав его более мягким, поддерживающим и понятным для человека с признаками выгорания. Устрани замечания критика. Не добавляй новых фактов, которых не было в исходном ответе или глоссарии."
    }
    messages = [system_prompt, {"role": "user", "content": f"Вопрос: {question}\n\nИсходный ответ: {answer}\n\nЗамечания: {critique}"}]
    data = _call_model(messages, model)
    return data.get("message", {}).get("content") or answer

def judge_agent(question: str, answer: str, final_answer: str, model: str) -> dict:
    system_prompt = {
        "role": "system",
        "content": "Ты — судья. Оцени, насколько итоговый ответ лучше исходного, по шкале от 1 до 10. Верни ТОЛЬКО JSON без лишнего текста и markdown-разметки: {\"score\": int, \"reason\": \"str\"}."
    }
    messages = [system_prompt, {"role": "user", "content": f"Вопрос: {question}\nИсходный: {answer}\nИтоговый: {final_answer}"}]
    try:
        data = _call_model(messages, model)
        content = data.get("message", {}).get("content", "").strip()
        
        # Очистка от markdown-блоков
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        result = json.loads(content)
        score = int(result.get("score", 0))
        return {"score": score, "reason": result.get("reason", "")}
    except Exception as e:
        return {"score": 0, "reason": f"Ошибка чтения JSON. Сырой ответ: {content}"}