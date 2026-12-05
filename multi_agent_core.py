# multi_agent_core.py — пайплайн
from agents import answer_agent, critic_agent, corrector_agent, judge_agent

def run_pipeline(question: str, model: str) -> dict:
    ans_result = answer_agent(question, model)
    answer = ans_result["answer"]
    if answer.startswith("Ответчик не смог"):
        return {"question": question, "answer": answer, "answer_steps": ans_result["steps"], "critique": "", "final": answer, "judge": {"score": 0, "reason": ""}, "changed": False}
    critique = critic_agent(question, answer, model)
    final = corrector_agent(question, answer, critique, model)
    judge = judge_agent(question, answer, final, model)
    return {"question": question, "answer": answer, "answer_steps": ans_result["steps"], "critique": critique, "final": final, "judge": judge, "changed": final != answer}
