from ..state import MedicalState
from ..tools.llm_tools import generate_final_report


def report_agent_node(state: MedicalState) -> MedicalState:
    final_report = generate_final_report(
        initial_case=state.get("initial_case", ""),
        answers=state.get("messages", []),
        diagnostic_summary=state.get("diagnostic_summary", ""),
        interim_care=state.get("interim_care", ""),
        physician_treatment=state.get("physician_treatment", ""),
    )
    return {"final_report": final_report, "next": "FINISH"}
