from ..state import MedicalState


def supervisor_node(state: MedicalState) -> MedicalState:
    if state.get("question_count") is None:
        state["question_count"] = 0
    # Initialize messages list if missing (replaces patient_answers)
    if state.get("messages") is None:
        state["messages"] = []
    if state.get("current_question") is None:
        state["current_question"] = ""
    if state.get("diagnostic_summary") is None:
        state["diagnostic_summary"] = ""
    if state.get("interim_care") is None:
        state["interim_care"] = ""
    if state.get("physician_treatment") is None:
        state["physician_treatment"] = ""
    if state.get("final_report") is None:
        state["final_report"] = ""
    if state.get("next") is None:
        state["next"] = "diagnostic_agent"
    return state
