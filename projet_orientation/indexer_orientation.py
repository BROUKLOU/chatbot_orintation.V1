# -*- coding: utf-8 -*-
"""indexer_orientation.py : (re)cree l'index ChromaDB des documents d'orientation.
A lancer une fois (hors ligne) apres avoir place les PDF dans documents_orientation/.
Modele: logique du TP6 (charger -> nettoyer -> decouper -> indexer).
"""
import os
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
import rag_outils as rag

load_dotenv(find_dotenv())
ICI = Path(__file__).parent
BASE = next((p for p in [ICI, *ICI.parents] if (p / "documents_orientation").is_dir()), ICI)
DOSSIER_DOCS = BASE / "documents_orientation"
DOSSIER_INDEX = str(BASE / "chroma_orientation")

def charger_documents():
    docs = []
    pdfs = sorted(DOSSIER_DOCS.glob("*.pdf"))
    txts = sorted(DOSSIER_DOCS.glob("*.txt"))
    if not pdfs and not txts:
        raise FileNotFoundError(f"Aucun PDF/TXT dans {DOSSIER_DOCS}. Ajoutez vos documents d'orientation.")
    for pdf in pdfs:
        pages = PyPDFLoader(str(pdf)).load()
        for p in pages:
            p.metadata["file_name"] = pdf.name
            p.metadata.setdefault("type", "guide_pdf")
            p.metadata.setdefault("statut", "en_vigueur")
        docs.extend(pages)
    # TXT (XLSX convertis en UTF-8 propre) et CSV (donnees 2026 extraites de la base)
    from langchain_core.documents import Document
    for txt in txts:
        content = txt.read_text(encoding='utf-8', errors='ignore').strip()
        if not content:
            continue
        meta = {"file_name": txt.name, "type": "historique_scores", "statut": "historique", "page_label": "1"}
        docs.append(Document(page_content=content, metadata=meta))
    for csvf in sorted(DOSSIER_DOCS.glob("*.csv")):
        content = csvf.read_text(encoding='utf-8', errors='ignore').strip()
        if not content:
            continue
        meta = {"file_name": csvf.name, "type": "donnees_2026", "statut": "en_vigueur", "page_label": "1"}
        docs.append(Document(page_content=content, metadata=meta))
    print(f"{len(docs)} documents/pages charges ({len(pdfs)} PDF, {len(txts)} TXT, {len(list(DOSSIER_DOCS.glob('*.csv')))} CSV).")
    return docs

def main():
    pages = charger_documents()
    rag.nettoyer(pages)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=150,
                                              separators=["\n\n", "\n", ". ", " ", ""])
    chunks = splitter.split_documents(pages)
    print(f"{len(chunks)} chunks.")
    emb = rag.embeddings_e5()
    # Recréer l'index
    if Path(DOSSIER_INDEX).exists():
        import shutil
        shutil.rmtree(DOSSIER_INDEX)
        print("Ancien index supprime.")
    vs = Chroma.from_documents(chunks, emb, collection_name="orientation",
                               persist_directory=DOSSIER_INDEX,
                               collection_metadata={"hnsw:space": "cosine"})
    print(f"Index cree: {vs._collection.count()} chunks -> {DOSSIER_INDEX}")

if __name__ == "__main__":
    main()
