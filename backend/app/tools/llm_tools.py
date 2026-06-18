import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.messages import SystemMessage, HumanMessage

# Load environment variables from .env file
load_dotenv(override=True)

basic_model = ChatOpenAI(model="gpt-4o-mini")
advanced_model = ChatOpenAI(model="gpt-4o")

def _extract_message_text(msg):
    """Extraire le texte d'un message (string ou HumanMessage/BaseMessage)."""
    if isinstance(msg, str):
        return msg
    elif hasattr(msg, "content"):
        # HumanMessage ou autre BaseMessage de LangGraph
        return str(msg.content)
    else:
        return str(msg)

def summarize_patient(initial_case: str, answers: list) -> str:
    """Utilise un LLM pour synthétiser les informations du patient de manière prudente et nuancée."""
    # Extraire le texte de chaque réponse (HumanMessage ou string)
    answers_text = [_extract_message_text(msg) for msg in answers]
    
    system_prompt = (
        "Vous êtes un assistant clinique académique. Répondez de façon concise, nuancée et prudente."
    )
    human_prompt = (
        "En vous basant sur le cas patient suivant et les réponses recueillies, formulez une synthèse clinique préliminaire prudente.\n\n"
        f"Cas initial : {initial_case}\n"
        f"Réponses patient : {' | '.join(answers_text)}\n\n"
        "Proposez une synthèse courte et nuancée qui n'émet pas de diagnostic définitif."
    )
    
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)]
    
    try:
        response = basic_model.invoke(messages)
        if response is not None:
            return response.content
    except Exception as e:
        print(f"Error in summarize_patient: {e}")
    
    return "Synthèse clinique préliminaire : le patient présente des symptômes nécessitant une évaluation médicale approfondie."

   

def generate_final_report(
    initial_case: str,
    answers: list,
    diagnostic_summary: str,
    interim_care: str,
    physician_treatment: str,
) -> str:
    """Génère un rapport final structuré en intégrant toutes les informations collectées, avec une conclusion prudente."""
    # Extraire le texte de chaque réponse (HumanMessage ou string)
    answers_text = [_extract_message_text(msg) for msg in answers]
    
    system_prompt = (
        "Vous êtes un assistant de rédaction médicale académique. Répondez de façon professionnelle et structurée."
    )
    human_prompt = (
        "Générez un rapport final structuré et professionnel en intégrant : le cas initial, les réponses du patient, "
        "la synthèse clinique préliminaire, la recommandation intermédiaire et l'avis du médecin. "
        "Terminez avec la mention explicite : « Ce système ne remplace pas une consultation médicale. »\n\n"
        f"Cas initial : {initial_case}\n"
        f"Réponses patient : {' | '.join(answers_text)}\n"
        f"Synthèse clinique préliminaire : {diagnostic_summary}\n"
        f"Recommandation intermédiaire : {interim_care}\n"
        f"Avis du médecin : {physician_treatment}\n"
    )
    
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)]
    
    try:
        response = advanced_model.invoke(messages)
        if response is not None:
            return response.content
    except Exception as e:
        print(f"Error in generate_final_report: {e}")
    
    return (
        f"Rapport final structuré\n\n"
        f"Cas initial : {initial_case}\n"
        f"Synthèse clinique préliminaire : {diagnostic_summary}\n"
        f"Recommandation intermédiaire : {interim_care}\n"
        f"Avis du médecin : {physician_treatment}\n\n"
        f"Ce système ne remplace pas une consultation médicale."
    )
