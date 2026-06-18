from .mcp_client import call_mcp_tool


def recommend_interim_care_tool(diagnostic_summary: str, initial_case: str) -> str:
    """Recommande des soins intermédiaires basés sur le résumé diagnostique et le cas initial, en utilisant un outil MCP spécialisé."""
    params = {
        "diagnostic_summary": diagnostic_summary,
        "initial_case": initial_case,
    }
    try:
        result = call_mcp_tool("recommend_interim_care", params)
        recommendation = result.get("recommendation")
        if recommendation:
            return recommendation
    except RuntimeError:
        pass

    return (
        "Recommandation intermédiaire : repos, hydratation et surveillance. "
        "En cas d’aggravation ou de signes nouveaux, consulter rapidement. "
        "Ce système ne remplace pas une consultation médicale."
    )
