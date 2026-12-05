# test_tools.py — тесты инструментов
from tools import lookup_glossary, read_notes

def test_lookup_existing():
    result = lookup_glossary("катастрофизация")
    assert "Когнитивное искажение" in result
    print("OK: lookup_glossary (существующий термин)")

def test_lookup_missing():
    result = lookup_glossary("несуществующий_термин")
    assert "не найден" in result
    print("OK: lookup_glossary (несуществующий термин)")

def test_lookup_empty():
    result = lookup_glossary("")
    assert "не найден" in result
    print("OK: lookup_glossary (пустой ввод)")

def test_read_notes_existing():
    result = read_notes("definition")
    assert len(result) > 0
    print("OK: read_notes (существующий файл)")

def test_read_notes_missing():
    result = read_notes("nonexistent_topic")
    assert "не найдено" in result
    print("OK: read_notes (несуществующий файл)")

if __name__ == "__main__":
    test_lookup_existing()
    test_lookup_missing()
    test_lookup_empty()
    test_read_notes_existing()
    test_read_notes_missing()
    print("\nВсе тесты пройдены успешно!")