from mcp.server.fastmcp import FastMCP
from rag_agent import consulter_documents as _documents
from rag_agent import consulter_livre as _livre
from outils_bu import chercher_disponibilite as _disponibilite

mcp = FastMCP("bibliotheque-ibn-rochd", host="127.0.0.1", port=8001)


@mcp.tool()
def consulter_documents(question: str) -> str:
    """Cherche dans les documents officiels de la bibliotheque :
    reglement, guide du lecteur et guide des services.
    Parametre : question (question complete, en francais).
    Ne sait PAS : les informations sur un livre precis, sa disponibilite,
    ni l'etat d'un compte lecteur."""
    return _documents(question)


@mcp.tool()
def consulter_livre(question: str) -> str:
    """Cherche dans les fiches du catalogue : titre, auteur, cote, rayon,
    nombre d'exemplaires AU TOTAL, pret autorise ou non.
    Parametre : question (question complete, en francais).
    Ne sait PAS : combien d'exemplaires sont disponibles aujourd'hui, ni
    la date de retour."""
    return _livre(question)


@mcp.tool()
def chercher_disponibilite(titre: str) -> str:
    """Cherche un livre par son titre dans la base et donne les
    exemplaires disponibles et la date de retour prevue.
    Parametre : titre (titre du livre, ou un mot du titre).
    Ne connait PAS le reglement, les services, l'auteur ni la cote."""
    return _disponibilite(titre)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
