from langgraph import graph

from .nodes import (
    ask_patient_node,
    diagnostic_agent_node,
    physician_review_node,
    report_agent_node,
    supervisor_node,
)
from .state import MedicalState


def _next_step(state: MedicalState) -> str:
    # Retourne l'étape suivante demandée par l'état partagé.
    # Cette fonction est utilisée par le noeud Supervisor pour orienter le graphe.
    return state.get("next", "diagnostic_agent")


def build_workflow_graph():
    # Création d'un graphe d'état LangGraph avec le schéma MedicalState.
    workflow = graph.StateGraph(state_schema=MedicalState)

    # Ajout des agents et nœuds du workflow.
    # Le Supervisor décide de la prochaine étape, puis chaque agent met à jour l'état.
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("diagnostic_agent", diagnostic_agent_node)
    workflow.add_node("ask_patient", ask_patient_node)
    workflow.add_node("physician_review", physician_review_node)
    workflow.add_node("report_agent", report_agent_node)

    # Le point d'entrée du graphe est le Supervisor.
    workflow.set_entry_point("supervisor")

    # Superviseur dirige le flux selon l'état `next`.
    # Il peut rediriger vers un agent métier, demander une attente humaine, ou terminer.
    workflow.add_conditional_edges(
        "supervisor",
        _next_step,
        path_map={
            "diagnostic_agent": "diagnostic_agent",
            "ask_patient": "ask_patient",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "FINISH": graph.END,
            "awaiting_patient_answer": graph.END,
            "awaiting_physician_review": graph.END,
        },
    )

    # Après chaque agent métier, on revient au Supervisor pour validation de l'étape suivante.
    workflow.add_edge("diagnostic_agent", "supervisor")
    workflow.add_edge("ask_patient", "supervisor")
    workflow.add_edge("physician_review", "supervisor")

    # Le graphe se termine lorsqu'on atteint le Report Agent et que celui-ci a fini.
    workflow.set_finish_point("report_agent")

    return workflow.compile()

compiled_graph = build_workflow_graph()
