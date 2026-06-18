import json
import os
from pathlib import Path

from fastapi import FastAPI, Query
from pydantic import BaseModel

# Prefer an in-memory saver from langgraph for lightweight memory usage.
try:
    from langgraph.checkpoint.memory import InMemorySaver
    INMEMORY_AVAILABLE = True
except Exception:
    InMemorySaver = None  # type: ignore
    INMEMORY_AVAILABLE = False

app = FastAPI(
    title="MCP Tool Server",
    description="Serveur MCP local pour les outils de question patient et recommandation intermédiaire.",
)

DATA_DIR = Path(__file__).resolve().parent / "data"
KNOWLEDGE_FILE = DATA_DIR / "clinical_knowledge.json"
MEMORY_STORE_DIR = DATA_DIR / "memory_store"

QUESTION_TEMPLATES = [
    "Pouvez-vous décrire vos symptômes principaux ?",
    "Depuis quand observez-vous ces symptômes ?",
    "Avez-vous de la fièvre, des frissons ou des sueurs ?",
    "Ressentez-vous des douleurs particulières ou des difficultés respiratoires ?",
    "Y a-t-il des éléments de votre environnement ou de vos antécédents qui vous semblent importants ?",
]


def _load_clinical_knowledge() -> list[dict[str, str]]:
    if not KNOWLEDGE_FILE.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        knowledge = [
            {
                "id": "respiratory_red_flags",
                "category": "red_flags",
                "text": "Signes de gravité respiratoire : essoufflement aigu, douleur thoracique, hémoptysie, cyanose ou troubles de conscience.",
            },
            {
                "id": "general_recommendation",
                "category": "interim_care",
                "text": "Recommandation prudente : repos, hydratation, alimentation légère, surveillance de la température et retour rapide vers un professionnel en cas d'aggravation.",
            },
            {
                "id": "fever_monitoring",
                "category": "monitoring",
                "text": "Pour une fièvre modérée, encourager la prise de liquides, la surveillance des signes de déshydratation et la consultation en cas de fièvre persistante au-delà de 48 heures.",
            },
            {
                "id": "benign_clinical_pattern",
                "category": "benign",
                "text": "Un cas bénin inclut des symptômes légers sans fièvre élevée, sans détresse respiratoire et sans douleur thoracique. La surveillance à domicile suffit souvent.",
            },
            {
                "id": "environmental_history",
                "category": "history",
                "text": "Les antécédents environnementaux et allergies doivent être pris en compte : exposition à des irritants, tabagisme, asthme, infections virales récentes.",
            },
        ]
        with KNOWLEDGE_FILE.open("w", encoding="utf-8") as fd:
            json.dump(knowledge, fd, ensure_ascii=False, indent=2)
        return knowledge

    with KNOWLEDGE_FILE.open("r", encoding="utf-8") as fd:
        return json.load(fd)



def _init_memory_store():
    """Initialise un store mémoire simple. Nous tentons d'utiliser InMemorySaver
    si disponible, sinon utilisons une simple liste en mémoire."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    memory_saver = None
    if INMEMORY_AVAILABLE:
        try:
            memory_saver = InMemorySaver()
        except Exception:
            memory_saver = None

    # Retourner l'instance (ou None) et charger les knowledge items séparément.
    return memory_saver


MEMORY_SAVER = _init_memory_store()
_CLINICAL_KNOWLEDGE_CACHE: list[dict[str, str]] | None = None


def _query_clinical_knowledge(query: str, n_results: int = 2) -> list[str]:
    query_lower = query.lower()
    # Si un saver mémoire existe et expose une recherche, essayer de l'utiliser.
    # Comme les interfaces peuvent varier, nous utilisons une recherche texte de secours
    # via le fichier JSON chargé en mémoire.
    knowledge = _load_clinical_knowledge()
    scored: list[tuple[int, str]] = []
    for item in knowledge:
        text_lower = item["text"].lower()
        score = sum(1 for term in ["respiratoire", "toux", "fièvre", "douleur", "antécédent", "allergie", "surveillance"] if term in query_lower and term in text_lower)
        if score:
            scored.append((score, item["text"]))

    if scored:
        return [text for _, text in sorted(scored, key=lambda item: item[0], reverse=True)][:n_results]

    return [item["text"] for item in knowledge[:n_results]]


def _choose_question(question_count: int) -> str:
    return QUESTION_TEMPLATES[min(question_count, len(QUESTION_TEMPLATES) - 1)]


def _recommendation_text(diagnostic_summary: str, initial_case: str) -> str:
    query = f"{initial_case} {diagnostic_summary}".strip()
    relevant = _query_clinical_knowledge(query)
    if "respiratoire" in diagnostic_summary.lower() or "toux" in diagnostic_summary.lower():
        base = (
            "Recommandation intermédiaire : repos, hydratation et surveillance rapprochée. "
            "Si la toux ou l’essoufflement s’aggrave, consulter rapidement. "
        )
    else:
        base = (
            "Recommandation intermédiaire : repos, hydratation, surveillance des symptômes et retour chez un médecin si l'état se dégrade. "
        )

    enrichment = " " + " ".join(relevant) if relevant else ""
    return f"{base}{enrichment} Ce système ne remplace pas une consultation médicale."


class AskQuestionResponse(BaseModel):
    question: str


class RecommendationResponse(BaseModel):
    recommendation: str


@app.get("/tool/ask_question", response_model=AskQuestionResponse)
def ask_question(
    question_count: int = Query(..., ge=0, le=10),
    initial_case: str = Query("", max_length=2000),
    previous_answers: str = Query("", max_length=4000),
) -> AskQuestionResponse:
    question = _choose_question(question_count)
    return AskQuestionResponse(question=question)


@app.get("/tool/recommend_interim_care", response_model=RecommendationResponse)
def recommend_interim_care(
    diagnostic_summary: str = Query("", max_length=4000),
    initial_case: str = Query("", max_length=2000),
) -> RecommendationResponse:
    recommendation = _recommendation_text(diagnostic_summary, initial_case)
    return RecommendationResponse(recommendation=recommendation)
