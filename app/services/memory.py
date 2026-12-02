# app/services/memory_service.py

from pathlib import Path

MEMORY_DIR = Path("memory")
HEADER = "# Mémoire de la conversation\n"
MAX_EXCHANGES = 5      # nombre d'échanges conservés
MAX_CHARS = 600        # taille max par message stocké


def _path(user_id: int) -> Path:
    return MEMORY_DIR / f"memoire_{user_id}.md"


def _clean(text: str) -> str:
    """Aplatit le texte pour ne pas casser la structure du fichier."""
    return " ".join(text.split())[:MAX_CHARS]


def reset_memory(user_id: int) -> None:
    """Vide la mémoire : à appeler au début d'une nouvelle conversation."""
    MEMORY_DIR.mkdir(exist_ok=True)
    _path(user_id).write_text(HEADER, encoding="utf-8")


def load_memory(user_id: int) -> str:
    path = _path(user_id)
    return path.read_text(encoding="utf-8") if path.exists() else ""


def append_exchange(user_id: int, question: str, answer: str) -> None:
    """Ajoute un échange et ne garde que les MAX_EXCHANGES derniers."""
    MEMORY_DIR.mkdir(exist_ok=True)
    content = load_memory(user_id) or HEADER
    parts = content.split("\n## ")
    exchanges = parts[1:]
    exchanges.append(
        f"Échange\n- Utilisateur : {_clean(question)}\n- Assistant : {_clean(answer)}"
    )
    exchanges = exchanges[-MAX_EXCHANGES:]
    _path(user_id).write_text(
        HEADER + "".join(f"\n## {e}" for e in exchanges) + "\n",
        encoding="utf-8",
    )