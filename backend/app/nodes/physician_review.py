from ..state import MedicalState


def physician_review_node(state: MedicalState) -> MedicalState:
    if not state.get("physician_treatment"):
        return {"next": "awaiting_physician_review"}
    return {"next": "report_agent"}
