from ..state import MedicalState
from ..tools.care_tools import recommend_interim_care_tool
from ..tools.llm_tools import summarize_patient
import logging

logger = logging.getLogger("backend.nodes.diagnostic_agent")
if not logger.handlers:
    logger.addHandler(logging.NullHandler())


def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    # Logique de diagnostic : poser des questions au patient, résumer les informations, recommander des soins intermédiaires, puis passer à la revue du médecin.
    question_count = state.get("question_count", 0)
    logger.debug("diagnostic_agent_node called question_count=%s diagnostic_summary_present=%s", question_count, bool(state.get("diagnostic_summary")))
    if question_count < 5:
        return {"next": "ask_patient"}

    if not state.get("diagnostic_summary"):
        summary = summarize_patient(
            state.get("initial_case", ""),
            state.get("messages", []),
        )
        interim = recommend_interim_care_tool(summary, state.get("initial_case", ""))
        return {
            "diagnostic_summary": summary,
            "interim_care": interim,
            "next": "physician_review",
        }

    return {"next": "physician_review"}
