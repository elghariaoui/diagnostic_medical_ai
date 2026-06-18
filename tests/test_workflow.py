from fastapi.testclient import TestClient
from backend.app import api as api_module


def _mock_invoke(state: dict) -> dict:
    # Simule l'exécution du graphe LangGraph de façon déterministe.
    s = dict(state)
    step = s.get("next")

    if step == "diagnostic_agent":
        qcount = s.get("question_count", 0)
        if qcount < 5:
            s["current_question"] = f"Question {qcount+1}: Décrivez..."
            s["next"] = "awaiting_patient_answer"
        else:
            s["diagnostic_summary"] = "Synthèse clinique simulée"
            s["interim_care"] = "Recommandation provisoire simulée"
            s["next"] = "awaiting_physician_review"

    elif step == "report_agent":
        s["final_report"] = "Rapport final simulé"
        s["next"] = "FINISH"

    return s


def test_full_workflow(monkeypatch):
    # Remplace compiled_graph.invoke par notre simulation
    monkeypatch.setattr(
        api_module,
        "compiled_graph",
        type("C", (), {"invoke": staticmethod(_mock_invoke)}),
    )

    client = TestClient(api_module.app)

    # Démarrer une consultation
    r = client.post("/consultation/start", json={"initial_case": "Toux et fièvre"})
    assert r.status_code == 200
    body = r.json()
    thread_id = body["thread_id"]
    state = body["state"]

    # Après démarrage, le graphe doit demander une réponse patient
    assert state["next"] == "awaiting_patient_answer"
    assert state.get("question_count", 0) == 0

    # Répondre aux 5 questions successives
    for i in range(5):
        ans = f"Réponse {i+1}: toto"
        r = client.post(
            "/consultation/resume",
            json={"thread_id": thread_id, "patient_answer": ans},
        )
        assert r.status_code == 200
        state = r.json()["state"]
        # le compteur doit augmenter
        assert state["question_count"] == i + 1

    # Après 5 réponses, on doit attendre la revue médecin
    assert state["next"] == "awaiting_physician_review"
    assert state["diagnostic_summary"] != ""

    # Simuler la revue médecin
    r = client.post(
        "/consultation/resume",
        json={"thread_id": thread_id, "physician_treatment": "Traitement test"},
    )
    assert r.status_code == 200
    state = r.json()["state"]

    # Le rapport final doit être disponible via l'endpoint dédié
    r = client.get(f"/consultation/{thread_id}/report")
    assert r.status_code == 200
    assert "final_report" in r.json()
