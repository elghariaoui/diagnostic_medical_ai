from uuid import uuid4
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .graph import compiled_graph
from .state import MedicalState, create_initial_state

# Configure backend logger
logger = logging.getLogger("backend")
if not logger.handlers:
    h = logging.StreamHandler()
    fmt = logging.Formatter("[BACKEND] %(asctime)s %(levelname)s: %(message)s")
    h.setFormatter(fmt)
    logger.addHandler(h)
    logger.setLevel(logging.DEBUG)

app = FastAPI(
    title="Clinical Orientation Workflow API",
    description="Workflow API for a preliminary clinical orientation simulation with LangGraph and FastAPI.",
)

# Stockage en mémoire des sessions de consultation.
# Dans un projet plus avancé, ceci serait remplacé par une base de données persistante.
sessions: dict[str, MedicalState] = {}


class SessionStartResponse(BaseModel):
    thread_id: str
    state: MedicalState


class ConsultationStartRequest(BaseModel):
    # Cas patient initial fourni par l'utilisateur.
    initial_case: str
    # Optionnel pour permettre de réutiliser un identifiant de session existant.
    thread_id: str | None = None


class ConsultationResumeRequest(BaseModel):
    # ID de la session à reprendre.
    thread_id: str
    # Réponse du patient à une question en attente.
    patient_answer: str | None = None
    # Avis ou traitement proposé par le médecin.
    physician_treatment: str | None = None


def _advance_graph(state: MedicalState) -> MedicalState:
    # Avance le graphe en invoquant le workflow compilé.
    # Le graphe gère lui-même les transitions entre les nœuds.
    try:
        logger.debug("_advance_graph: invoking compiled_graph with next=%s question_count=%s", state.get("next"), state.get("question_count"))
        # Invoque le graphe et retourne l'état final
        result = compiled_graph.invoke(state)
        logger.debug("_advance_graph: result next=%s question_count=%s", result.get("next"), result.get("question_count"))
        return result
    except Exception as e:
        logger.exception("Error advancing graph: %s", e)
        return state


@app.post("/sessions/start", response_model=SessionStartResponse)
def start_session():
    # Crée une session vide et retourne un identifiant de thread.
    thread_id = uuid4().hex
    state = create_initial_state("")
    sessions[thread_id] = state
    logger.info("start_session created %s", thread_id)
    return {"thread_id": thread_id, "state": state}


@app.post("/consultation/start", response_model=SessionStartResponse)
def start_consultation(request: ConsultationStartRequest):
    # Démarre une nouvelle consultation à partir d'un cas patient.
    thread_id = request.thread_id or uuid4().hex
    state = create_initial_state(request.initial_case)
    sessions[thread_id] = state
    logger.info("start_consultation %s initial_case=%s", thread_id, request.initial_case)
    state = _advance_graph(state)
    sessions[thread_id] = state
    logger.debug("start_consultation %s -> next=%s question_count=%s", thread_id, state.get("next"), state.get("question_count"))
    return {"thread_id": thread_id, "state": state}


@app.post("/consultation/resume", response_model=SessionStartResponse)
def resume_consultation(request: ConsultationResumeRequest):
    # Reprend une consultation après une réponse patient ou un avis médecin.
    state = sessions.get(request.thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session introuvable")

    logger.info("resume_consultation %s patient_answer=%s physician_treatment=%s", request.thread_id, bool(request.patient_answer), bool(request.physician_treatment))

    if request.patient_answer:
        # Si le graphe est en attente de réponse patient, on stocke la réponse dans `messages` et on relance.
        if state.get("next") != "awaiting_patient_answer":
            raise HTTPException(status_code=400, detail="Aucune question en attente de réponse")
        messages = state.get("messages", [])
        messages.append(request.patient_answer)
        state["messages"] = messages
        # Maintenir un compteur simple du nombre de questions posées.
        state["question_count"] = len(messages)
        state["next"] = "diagnostic_agent"
        state = _advance_graph(state)
        logger.debug("resume_consultation %s after patient_answer -> next=%s question_count=%s", request.thread_id, state.get("next"), state.get("question_count"))

    elif request.physician_treatment:
        # Si le graphe est en attente de l'avis médical, on enregistre l'avis et on continue.
        if state.get("next") != "awaiting_physician_review":
            raise HTTPException(status_code=400, detail="Aucune revue médecin en attente")
        state["physician_treatment"] = request.physician_treatment
        state["next"] = "report_agent"
        state = _advance_graph(state)
        logger.debug("resume_consultation %s after physician_treatment -> next=%s", request.thread_id, state.get("next"))

    else:
        raise HTTPException(status_code=400, detail="patient_answer ou physician_treatment requis")

    sessions[request.thread_id] = state
    return {"thread_id": request.thread_id, "state": state}


@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str) -> MedicalState:
    state = sessions.get(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session introuvable")
    logger.debug("get_consultation %s -> next=%s question_count=%s", thread_id, state.get("next"), state.get("question_count"))
    return state


@app.get("/consultation/{thread_id}/report")
def get_final_report(thread_id: str) -> dict[str, str]:
    state = sessions.get(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session introuvable")
    report = state.get("final_report")
    if not report:
        raise HTTPException(status_code=404, detail="Rapport final non disponible")
    logger.info("get_final_report %s retrieved", thread_id)
    return {"final_report": report}
