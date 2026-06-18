from typing import List

from .mcp_client import call_mcp_tool

QUESTION_TEMPLATES = [
    # Ordre modifié : question sur la fièvre en premier pour cas d'orientation rapide
    "Avez-vous de la fièvre, des frissons ou des sueurs ?",
    "Pouvez-vous décrire vos symptômes principaux ?",
    "Depuis quand observez-vous ces symptômes ?",
    "Ressentez-vous des douleurs particulières ou des difficultés respiratoires ?",
    "Y a-t-il des éléments de votre environnement ou de vos antécédents qui vous semblent importants ?",
]


def ask_patient_tool(question_count: int, previous_answers: List, initial_case: str) -> str:
    # Extraire le texte des messages (qui peuvent être des HumanMessage ou des strings)
    answers_text = []
    for msg in previous_answers:
        if isinstance(msg, str):
            answers_text.append(msg)
        elif hasattr(msg, "content"):
            # HumanMessage ou autre BaseMessage de LangGraph
            answers_text.append(str(msg.content))
        else:
            answers_text.append(str(msg))
    
    params = {
        "question_count": question_count,
        "initial_case": initial_case,
        "previous_answers": "\n".join(answers_text),
    }
    try:
        result = call_mcp_tool("ask_question", params)
        question = result.get("question")
        if question:
            return question
    except RuntimeError:
        pass

    index = min(question_count, len(QUESTION_TEMPLATES) - 1)
    return QUESTION_TEMPLATES[index]
