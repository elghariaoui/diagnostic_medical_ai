from typing import Annotated
from typing_extensions import Literal, TypedDict
from langgraph.graph.message import add_messages

# Énumération des étapes possibles du workflow.
# Le contrôleur (Supervisor) utilise cette valeur pour décider de la suite du processus.
WorkflowStep = Literal[
    "diagnostic_agent",
    "ask_patient",
    "physician_review",
    "report_agent",
    "FINISH",
    "awaiting_patient_answer",
    "awaiting_physician_review",
]

# Définition du schéma d'état partagé du graphe.
# Chaque clé représente une partie de l'information médicale collectée ou générée.
class MedicalState(TypedDict, total=False):
    initial_case: str
    question_count: int
    # `messages` est une liste append-only gérée par LangGraph via le reducer `add_messages`.
    # Utiliser `Annotated[list, add_messages]` permet à un MessageGraph d'agréger
    # automatiquement les messages produits par différents nœuds.
    messages: Annotated[list, add_messages]
    current_question: str
    diagnostic_summary: str
    interim_care: str
    physician_treatment: str
    final_report: str
    next: WorkflowStep


def create_initial_state(initial_case: str) -> MedicalState:
    # Initialise l'état partagé pour une nouvelle consultation.
    # `initial_case` contient la description fournie par l'utilisateur.
    # `next` indique la première étape à exécuter dans le graphe.
    return {
        "initial_case": initial_case,
        "question_count": 0,
        # Initialise la liste de messages vide.
        "messages": [],
        "current_question": "",
        "diagnostic_summary": "",
        "interim_care": "",
        "physician_treatment": "",
        "final_report": "",
        "next": "diagnostic_agent",
    }
