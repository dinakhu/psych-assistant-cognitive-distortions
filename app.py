# app.py — Streamlit-интерфейс
import streamlit as st
import json
import requests
import pandas as pd
from multi_agent_core import run_pipeline

st.set_page_config(page_title="Мультиагентный ассистент психолога", layout="wide")

# --- Сайдбар ---
with st.sidebar:
    st.header("⚙️ Настройки")
    model = st.selectbox("Модель", ["qwen2.5:3b-instruct", "qwen2.5:7b-instruct"])
    show_steps = st.checkbox("Показывать шаги Ответчика", value=True)
    use_judge = st.checkbox("Вызывать судью", value=True)
    if st.button("Очистить историю"):
        st.session_state.messages = [{"role": "system", "content": "Ты — ассистент психолога."}]
        st.rerun()

# --- Основная область ---
st.title("🧠 Мультиагентный ассистент психолога")
st.subheader("Тема: Когнитивные искажения")
st.caption("⚠️ Ассистент не заменяет консультацию специалиста. Ответы носят информационный характер.")

# --- Инициализация истории ---
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": "Ты — ассистент психолога."}]

# --- Пустое состояние ---
if len(st.session_state.messages) <= 1:
    st.write("👋 Здравствуйте! Я помогу разобраться в когнитивных искажениях. Спросите меня о чём-нибудь.")
    col1, col2, col3, col4 = st.columns(4)
    examples = ["Что такое катастрофизация?", "Объясни сверхобобщение.", "Приведи пример персонализации.", "Что такое чтение мыслей?"]
    for i, (col, ex) in enumerate(zip([col1, col2, col3, col4], examples)):
        if col.button(ex, key=f"ex_{i}"):
            st.session_state.messages.append({"role": "user", "content": ex})
            st.rerun()

# --- Отображение истории ---
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    elif msg["role"] == "assistant":
        st.chat_message("assistant").write(msg["content"])

# --- Поле ввода ---
if prompt := st.chat_input("Ваш вопрос:"):
    if prompt.strip():
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.rerun()

# --- Обработка последнего вопроса ---
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    question = st.session_state.messages[-1]["content"]
    try:
        with st.spinner("Агенты работают..."):
            result = run_pipeline(question, model)
        answer, critique, final = result["answer"], result["critique"], result["final"]
        judge = result["judge"] if use_judge else None
        changed = result["changed"]
        steps = result["answer_steps"]

        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("1. Ответчик")
            st.write(answer)
            if show_steps and steps:
                with st.expander("🔧 Шаги"):
                    for step in steps:
                        st.write(f"**Шаг {step['step']}**")
                        for tc in step["tool_calls"]:
                            st.write(f"- `{tc['name']}` ({tc['args']}) → {tc['result'][:100]}...")
        with col2:
            st.subheader("2. Критик")
            st.write(critique)
        with col3:
            st.subheader("3. Корректор")
            st.write(final)
            if changed:
                st.success("Корректор улучшил ответ")
            else:
                st.info("Критик не нашёл проблем")

        if judge:
            st.metric("Оценка судьи", f"{judge['score']}/10")
            st.caption(judge["reason"])

        st.session_state.messages.append({"role": "assistant", "content": final})

    except ConnectionError:
        st.error("Ollama не запущена. Запустите приложение Ollama.")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            st.error(f"Модель не найдена. Выполните: ollama pull {model}")
        else:
            st.error(f"Ошибка HTTP: {e}")
    except Exception as e:
        st.error(f"Произошла ошибка: {e}")
