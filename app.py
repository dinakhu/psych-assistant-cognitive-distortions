# app.py — Streamlit-интерфейс
import streamlit as st
import requests
from multi_agent_core import run_pipeline

st.set_page_config(page_title="Мультиагентный ассистент психолога", layout="wide")

# --- Сайдбар ---
with st.sidebar:
    st.header("⚙️ Настройки")
    model = st.selectbox("Модель", ["qwen2.5:3b-instruct", "qwen2.5:7b-instruct"])
    show_steps = st.checkbox("Показывать шаги Ответчика", value=True)
    use_judge = st.checkbox("Вызывать судью", value=True)
    if st.button("Очистить историю"):
        st.session_state.messages = []
        st.rerun()

# --- Основная область ---
st.title("🧠 Мультиагентный ассистент психолога")
st.subheader("Тема: Когнитивные искажения")
st.caption("⚠️ Ассистент не заменяет консультацию специалиста. Ответы носят информационный характер.")

# --- Создаем вкладки ---
tab1, tab2 = st.tabs(["💬 Свободный чат", "📝 Дневник мыслей (КПТ)"])

# ==========================================
# ВКЛАДКА 1: СВОБОДНЫЙ ЧАТ
# ==========================================
with tab1:
    # Инициализация истории (без системных сообщений)
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Пустое состояние
    if len(st.session_state.messages) == 0:
        st.write("👋 Здравствуйте! Я помогу разобраться в когнитивных искажениях. Спросите меня о чём-нибудь.")
        col1, col2, col3, col4 = st.columns(4)
        examples = ["Что такое катастрофизация?", "Объясни сверхобобщение.", "Приведи пример персонализации.", "Что такое чтение мыслей?"]
        for i, (col, ex) in enumerate(zip([col1, col2, col3, col4], examples)):
            if col.button(ex, key=f"ex_{i}"):
                st.session_state.messages.append({"role": "user", "content": ex})
                st.rerun()

    # Отображение истории
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.chat_message("user", avatar="👤").write(msg["content"])
        elif msg["role"] == "assistant":
            st.chat_message("assistant", avatar="🧠").write(msg["content"])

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
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.subheader("1. Ответчик 🧠")
                st.write(result["answer"])
                if show_steps and result["answer_steps"]:
                    with st.expander("🔧 Шаги"):
                        for step in result["answer_steps"]:
                            st.write(f"**Шаг {step['step']}**")
                            for tc in step["tool_calls"]:
                                st.write(f"- `{tc['name']}` ({tc['args']}) → {tc['result'][:100]}...")
            with col2:
                st.subheader("2. Критик 🕵️‍♂️")
                st.write(result["critique"])
            with col3:
                st.subheader("3. Корректор 🩺")
                st.write(result["final"])
                if result["changed"]: 
                    st.success("Корректор улучшил ответ")
                else: 
                    st.info("Критик не нашёл проблем")

            if use_judge:
                st.metric("Оценка судьи ⚖️", f"{result['judge']['score']}/10")
                st.caption(result['judge']['reason'])

            st.session_state.messages.append({"role": "assistant", "content": result["final"]})
            st.rerun()

        except ConnectionError:
            st.warning("👋 Это демо-версия интерфейса. Полноценный мультиагентный ассистент работает только при локальном запуске с Ollama.")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                st.error(f"Модель не найдена. Выполните: ollama pull {model}")
            else:
                st.error(f"Ошибка HTTP: {e}")
        except Exception as e:
            st.error(f"Произошла ошибка: {e}")

# ==========================================
# ВКЛАДКА 2: ДНЕВНИК МЫСЛЕЙ
# ==========================================
with tab2:
    st.markdown("### 📝 Анализ автоматических мыслей")
    st.write("Опишите ситуацию, которая вас расстроила. Агенты помогут найти в ваших мыслях когнитивные искажения.")
    
    with st.form("thought_diary"):
        situation = st.text_area("1. Ситуация (Что произошло?)", placeholder="Например: Меня не позвали на обед коллеги.")
        thought = st.text_area("2. Автоматическая мысль (Что вы подумали?)", placeholder="Например: Они меня ненавидят и считают скучной.")
        emotion = st.selectbox("3. Эмоция", ["Тревога", "Грусть", "Злость", "Вина", "Стыд"])
        
        submitted = st.form_submit_button("Проанализировать с агентами")
        
    if submitted:
        if not situation or not thought:
            st.error("Пожалуйста, заполните поля «Ситуация» и «Автоматическая мысль».")
        else:
            # Формируем сложный запрос для агентов
            diary_prompt = f"Пациент описывает ситуацию: '{situation}'. У него возникла автоматическая мысль: '{thought}'. Он испытывает эмоцию: {emotion}. Проанализируй эту мысль, найди когнитивные искажения и дай бережный совет."
            
            try:
                with st.spinner("Агенты анализируют вашу мысль..."):
                    result = run_pipeline(diary_prompt, model)
                
                st.success("Анализ завершен!")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.subheader("1. Ответчик 🧠")
                    st.write(result["answer"])
                with col2:
                    st.subheader("2. Критик 🕵️‍♂️")
                    st.write(result["critique"])
                with col3:
                    st.subheader("3. Корректор 🩺")
                    st.write(result["final"])
                
                if use_judge:
                    st.metric("Оценка судьи ⚖️", f"{result['judge']['score']}/10")
                    st.caption(result['judge']['reason'])
            except ConnectionError:
                st.warning("👋 Это демо-версия. На облачном сервере нет нейросети. Запустите проект локально с Ollama, чтобы увидеть анализ.")
            except Exception as e:
                st.error(f"Ошибка: {e}")