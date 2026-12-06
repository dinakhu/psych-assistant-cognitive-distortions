# tools.py — инструменты для агентов
import json
import os

# Список описаний инструментов для модели
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_glossary",
            "description": "Ищет определение психологического термина в глоссарии.",
            "parameters": {
                "type": "object",
                "required": ["term"],
                "properties": {
                    "term": {"type": "string", "description": "Термин, например «катастрофизация»"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_notes",
            "description": "Читает тематическую заметку по психологии.",
            "parameters": {
                "type": "object",
                "required": ["topic"],
                "properties": {
                    "topic": {"type": "string", "description": "Тема заметки, например «definition»"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": "Ищет информацию в научных статьях и книгах по выгоранию. Используй, если в глоссарии нет ответа.",
            "parameters": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {"type": "string", "description": "Поисковый запрос, например 'профилактика выгорания'"}
                }
            }
        }
    }
]

def lookup_glossary(term: str) -> str:
    """Ищет определение термина в glossary.json."""
    if not term or not term.strip():
        return "Термин не найден в глоссарии."
    try:
        with open("data/glossary.json", "r", encoding="utf-8") as f:
            glossary = json.load(f)
        return glossary.get(term.strip().lower(), f"Термин «{term}» не найден в глоссарии.")
    except FileNotFoundError:
        return "Ошибка: файл glossary.json не найден."
    except json.JSONDecodeError:
        return "Ошибка: файл glossary.json содержит некорректный JSON."

def read_notes(topic: str) -> str:
    """Читает файл заметки по теме."""
    if not topic or not topic.strip():
        return "Заметок по теме не найдено."
    filepath = f"data/notes/{topic.strip()}.txt"
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"Заметок по теме «{topic}» не найдено."