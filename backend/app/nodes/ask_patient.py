from ..state import MedicalState
from ..tools.patient_tools import ask_patient_tool
import logging

logger = logging.getLogger("backend.nodes.ask_patient")
if not logger.handlers:
    logger.addHandler(logging.NullHandler())


def ask_patient_node(state: MedicalState) -> MedicalState:
    question_count = state.get("question_count", 0)
    question = ask_patient_tool(
        question_count,
        state.get("messages", []),
        state.get("initial_case", ""),
    )
    logger.debug("ask_patient_node generated question_count=%s question=%s", question_count, question)
    return {
        "current_question": question,
        "next": "awaiting_patient_answer",
    }
