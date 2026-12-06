# app.py — Чистый и современный интерфейс (с RAG)
import streamlit as st
import requests
import json
import random
import pandas as pd
from multi_agent_core import run_pipeline
from rag_engine import build_database # Импорт для RAG

# --- Настройка страницы ---
st.set_page_config(page_title="AI Психолог: Выгорание", page_icon="🔋", layout="wide")

# --- Загрузка данных ---
try:
    with open("data/glossary.json", "r", encoding="utf-8") as f:
        glossary = json.load(f)
    with open("test_questions.json", "r", encoding="utf-8") as f:
        test_questions = json.load(f)
except Exception:
    glossary = {}
    test_questions = []

# --- Сайдбар ---
with st.sidebar:
    st.title("⚙️ Настройки")
    model = st.selectbox("Модель", ["qwen2.5:3b-instruct", "qwen2.5:7b-instruct"])
    show_steps = st.checkbox("Показывать шаги Ответчика", value=True)
    use_judge = st.checkbox("Вызывать судью", value=True)
    
    st.divider()
    
    # Кнопка создания RAG-базы
    st.subheader("📚 База знаний (RAG)")
    if st.button("Обновить базу знаний", use_container_width=True):
        with st.spinner("Читаем документы и создаем базу..."):
            msg = build_database()
            st.success(msg)

    st.divider()
    
    # Учебный режим
    st.subheader("🎲 Учебный режим")
    if st.button("Случайный термин", use_container_width=True):
        if glossary:
            random_term = random.choice(list(glossary.keys()))
            st.info(f"**{random_term.capitalize()}**\n\n{glossary[random_term]}")
        else:
            st.warning("Глоссарий не загружен.")

    st.divider()
    if st.button("Очистить чат", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- Основная область ---
st.title("🔋 Мультиагентный ассистент психолога")
st.write("Тема: **Синдром эмоционального выгорания**")
st.caption("⚠️ Ассистент не заменяет консультацию специалиста. Ответы носят информационный характер.")
st.divider()

# --- Создаем 3 вкладки ---
tab1, tab2, tab3 = st.tabs(["💬 Чат", "📝 Дневник выгорания", "📊 Оценка (Тест)"])

# ==========================================
# ВКЛАДКА 1: ЧАТ
# ==========================================
with tab1:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Приветствие и кнопки-примеры
    if len(st.session_state.messages) == 0:
        st.write("👋 Здравствуйте! Задайте вопрос о синдроме эмоционального выгорания, и я помогу вам разобраться.")
        col1, col2, col3 = st.columns(3)
        if col1.button("Что такое выгорание?"): 
            st.session_state.messages.append({"role": "user", "content": "Что такое выгорание?"})
            st.rerun()
        if col2.button("Объясни деперсонализацию"): 
            st.session_state.messages.append({"role": "user", "content": "Объясни термин деперсонализация"})
            st.rerun()
        if col3.button("Чем опасен дистресс?"): 
            st.session_state.messages.append({"role": "user", "content": "Чем опасен дистресс?"})
            st.rerun()

    # Отображение истории
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            
            if msg["role"] == "assistant" and "result" in msg:
                res = msg["result"]
                with st.expander("👀 Посмотреть, как работали агенты"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown("#### 1. 🧠 Ответчик")
                        st.info(res["answer"])
                        if show_steps and res.get("answer_steps"):
                            for step in res["answer_steps"]:
                                for tc in step["tool_calls"]:
                                    st.caption(f"🔧 Вызван: `{tc['name']}`")
                    with col2:
                        st.markdown("#### 2. 🕵️‍♂️ Критик")
                        if "Проблем не найдено" in res["critique"]:
                            st.success("Проблем не найдено")
                        else:
                            st.warning(res["critique"])
                    with col3:
                        st.markdown("#### 3. 🩺 Корректор")
                        st.success(res["final"])
                    
                    if use_judge:
                        st.metric("Оценка судьи ⚖️", f"{res['judge']['score']}/10")
                        st.caption(f"*{res['judge']['reason']}*")

    # Поле ввода
    if prompt := st.chat_input("Ваш вопрос:"):
        if prompt.strip():
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.rerun()

    # Обработка последнего вопроса
    if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
        question = st.session_state.messages[-1]["content"]
        try:
            with st.spinner("Агенты работают..."):
                result = run_pipeline(question, model)
            
            st.session_state.messages.append({
                "role": "assistant", 
                "content": result["final"],
                "result": result
            })
            st.rerun()

        except ConnectionError:
            st.warning("👋 Это демо-версия интерфейса. Полноценная работа агентов доступна только при локальном запуске с Ollama.")
        except Exception as e:
            st.error(f"Ошибка: {e}")

# ==========================================
# ВКЛАДКА 2: ДНЕВНИК ВЫГОРАНИЯ
# ==========================================
with tab2:
    st.subheader("📝 Дневник выгорания")
    st.write("Опишите ситуацию на работе или учебе, и агенты помогут оценить уровень стресса и найти признаки выгорания.")
    
    with st.form("burnout_diary"):
        situation = st.text_input("1. Ситуация (Что произошло?)", placeholder="Меня завалили отчетами, я не успеваю сдавать дедлайны.")
        thought = st.text_input("2. Мысль (Что вы подумали?)", placeholder="Я ни на что не гожусь, я не справлюсь с этим.")
        emotion = st.selectbox("3. Эмоция", ["Апатия", "Истощение", "Раздражение", "Тревога", "Безразличие"])
        submitted = st.form_submit_button("🧠 Проанализировать")
        
    if submitted:
        if not situation or not thought:
            st.error("Заполните поля «Ситуация» и «Мысль».")
        else:
            diary_prompt = f"Пациент описывает ситуацию: '{situation}'. У него возникла мысль: '{thought}'. Он испытывает эмоцию: {emotion}. Проанализируй эту ситуацию на предмет признаков эмоционального выгорания и дай бережный совет."
            try:
                with st.spinner("Анализируем..."):
                    result = run_pipeline(diary_prompt, model)
                
                st.divider()
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown("#### 🧠 Ответчик")
                    st.info(result["answer"])
                with col2:
                    st.markdown("#### 🕵️‍♂️ Критик")
                    st.warning(result["critique"])
                with col3:
                    st.markdown("#### 🩺 Корректор")
                    st.success(result["final"])
                
                if use_judge:
                    st.metric("Оценка судьи ⚖️", f"{result['judge']['score']}/10")
                
                full_text = f"ДНЕВНИК ВЫГОРАНИЯ\nСитуация: {situation}\nМысль: {thought}\nИтог: {result['final']}"
                st.download_button("📥 Скачать результат (.txt)", data=full_text, file_name="burnout_diary.txt")
            except ConnectionError:
                st.warning("👋 Это демо-версия. Запустите локально с Ollama, чтобы увидеть анализ.")
            except Exception as e:
                st.error(f"Ошибка: {e}")

# ==========================================
# ВКЛАДКА 3: ОЦЕНКА (ТЕСТ)
# ==========================================
with tab3:
    st.subheader("📊 Автоматическая оценка")
    st.write("Система прогонит тестовые вопросы и оценит, как справляются агенты.")
    
    if st.button("🚀 Прогнать все тесты", type="primary"):
        if not test_questions:
            st.error("Файл test_questions.json не найден.")
        else:
            results = []
            progress = st.progress(0)
            
            for i, q in enumerate(test_questions):
                try:
                    res = run_pipeline(q["question"], model)
                    critic_found = "Проблем не найдено" not in res["critique"]
                    results.append({
                        "Вопрос": q["question"],
                        "Оценка": res["judge"]["score"],
                        "Критик нашел ошибки": "Да" if critic_found else "Нет",
                        "Корректор изменил": "Да" if res["changed"] else "Нет"
                    })
                except Exception as e:
                    if "Connection" in str(e) or "Ollama" in str(e):
                        st.warning("👋 В демо-версии (в облаке) недоступен запуск тестов. Тесты работают при локальном запуске с Ollama.")
                        break
                    else:
                        st.error(f"Ошибка: {e}")
                        break
                progress.progress((i + 1) / len(test_questions))
            
            if results:
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True)
                
                avg_score = df["Оценка"].mean()
                pct_critic = (df["Критик нашел ошибки"] == "Да").mean() * 100
                
                col1, col2 = st.columns(2)
                col1.metric("Средняя оценка", f"{avg_score:.1f}/10")
                col2.metric("Доля замечаний", f"{pct_critic:.0f}%")