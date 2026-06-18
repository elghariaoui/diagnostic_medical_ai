import os
import logging

import streamlit as st
import requests

# Configure logger for frontend
logger = logging.getLogger("frontend")
if not logger.handlers:
    h = logging.StreamHandler()
    fmt = logging.Formatter("[FRONTEND] %(asctime)s %(levelname)s: %(message)s")
    h.setFormatter(fmt)
    logger.addHandler(h)
    logger.setLevel(logging.DEBUG)
import time

try:
    BACKEND_URL = st.secrets["backend_url"]
except Exception:
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def start_session(initial_case: str) -> dict:
    payload = {"initial_case": initial_case}
    logger.debug("start_session -> POST %s with %s", f"{BACKEND_URL}/consultation/start", payload)
    response = requests.post(f"{BACKEND_URL}/consultation/start", json=payload, timeout=10)
    try:
        response.raise_for_status()
    except Exception as e:
        logger.exception("start_session failed: %s", e)
        raise
    data = response.json()
    logger.debug("start_session <- %s", data)
    return data


def resume_session(thread_id: str, patient_answer: str | None = None, physician_treatment: str | None = None) -> dict:
    payload = {"thread_id": thread_id}
    if patient_answer is not None:
        payload["patient_answer"] = patient_answer
    if physician_treatment is not None:
        payload["physician_treatment"] = physician_treatment
    logger.debug("resume_session -> POST %s with %s", f"{BACKEND_URL}/consultation/resume", payload)
    response = requests.post(f"{BACKEND_URL}/consultation/resume", json=payload, timeout=10)
    try:
        response.raise_for_status()
    except Exception as e:
        logger.exception("resume_session failed: %s", e)
        raise
    data = response.json()
    logger.debug("resume_session <- %s", data)
    return data


def get_consultation_state(thread_id: str) -> dict:
    logger.debug("get_consultation_state -> GET %s", f"{BACKEND_URL}/consultation/{thread_id}")
    response = requests.get(f"{BACKEND_URL}/consultation/{thread_id}", timeout=10)
    try:
        response.raise_for_status()
    except Exception as e:
        logger.exception("get_consultation_state failed: %s", e)
        raise
    data = response.json()
    logger.debug("get_consultation_state <- %s", data)
    return data


def app():
    st.title("Orientation Clinique Préliminaire")
    state = st.session_state

    if "thread_id" not in state:
        state.thread_id = None
        state.current_state = None

    if state.thread_id is None:
        st.header("Commencer une nouvelle consultation")
        initial_case = st.text_area("Description du cas patient", height=180)
        if st.button("Démarrer la consultation") and initial_case.strip():
            try:
                with st.spinner("Initialisation de la consultation..."):
                    result = start_session(initial_case.strip())
                    state.thread_id = result["thread_id"]
                    state.current_state = result["state"]
                    logger.info("Nouvelle session démarrée: %s", state.thread_id)
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur lors du démarrage: {str(e)}")
        return

    current = state.current_state or get_consultation_state(state.thread_id)
    state.current_state = current
    if "poll_count" not in state:
        state.poll_count = 0

    st.sidebar.markdown(f"**Thread ID**: {state.thread_id}")
    st.subheader("État de la consultation")

    status = current.get("next", "diagnostic_agent")
    logger.debug("Affichage état thread=%s next=%s question_count=%s", state.thread_id, status, current.get("question_count"))
    st.write("**Étape en cours :**", status)
    st.write("**Résumé clinique préliminaire :**", current.get("diagnostic_summary", "—"))
    st.write("**Recommandation intermédiaire :**", current.get("interim_care", "—"))

    if status == "awaiting_patient_answer":
        st.write("### Question patient")
        st.write(current.get("current_question", "—"))
        answer = st.text_area("Votre réponse", height=140)
        if st.button("Envoyer la réponse") and answer.strip():
            try:
                with st.spinner("Traitement de la réponse..."):
                    result = resume_session(state.thread_id, patient_answer=answer.strip())
                    state.current_state = result["state"]
                    logger.info("Réponse patient envoyée pour %s (count=%s)", state.thread_id, state.current_state.get("question_count"))
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur: {str(e)}")
        return

    if status == "awaiting_physician_review":
        st.write("### Revue médecin")
        st.write("Synthèse clinique préliminaire :")
        st.write(current.get("diagnostic_summary", "—"))
        st.write("Recommandation intermédiaire :")
        st.write(current.get("interim_care", "—"))
        treatment = st.text_area("Traitement ou conduite à tenir proposée par le médecin", height=140)
        if st.button("Soumettre l’avis du médecin") and treatment.strip():
            try:
                with st.spinner("Génération du rapport final..."):
                    result = resume_session(state.thread_id, physician_treatment=treatment.strip())
                    state.current_state = result["state"]
                    logger.info("Avis médecin soumis pour %s", state.thread_id)
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur: {str(e)}")
        return

    if status == "FINISH":
        st.write("### Rapport final")
        st.write(current.get("final_report", "Le rapport est en cours de génération."))
        return

    # États de traitement asynchrone où le backend travaille (LLM / LangGraph).
    processing_steps = {"diagnostic_agent", "ask_patient", "report_agent"}
    if status in processing_steps:
        # Limiter le polling automatique pour ne pas bloquer indéfiniment.
        if state.poll_count < 20:
            state.poll_count += 1
            with st.spinner("Le workflow s'exécute, attente..."):
                time.sleep(0.8)
                try:
                    new_state = get_consultation_state(state.thread_id)
                    # Si l'état a changé, mettre à jour et relancer le script.
                    logger.debug("Polling #%s for %s -> next=%s", state.poll_count, state.thread_id, new_state.get("next"))
                    if new_state.get("next") != current.get("next") or new_state.get("question_count") != current.get("question_count"):
                        state.current_state = new_state
                        st.rerun()
                except Exception as e:
                    logger.exception("Erreur polling get_consultation_state: %s", e)
                    st.error(f"Erreur de récupération de l'état: {e}")
        else:
            st.write("Le workflow est en cours. Actualisez la page si nécessaire.")
            if st.button("Actualiser maintenant"):
                try:
                    state.current_state = get_consultation_state(state.thread_id)
                    state.poll_count = 0
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur: {e}")
        return


if __name__ == "__main__":
    app()
