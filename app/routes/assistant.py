# app/routes/assistant.py

import logging

from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from app.services.assistant_service import ask_assistant
from app.services.memory import reset_memory


assistant_bp = Blueprint(
    "assistant",
    __name__,
    url_prefix="/api/assistant"
)


def _get_user_id():
    """
    Retourne l'id utilisateur extrait du JWT vérifié, ou None si invalide.
    L'id vient toujours du token, jamais du corps de la requête.
    """
    try:
        return int(get_jwt_identity())
    except (TypeError, ValueError):
        return None


@assistant_bp.route("/", methods=["POST"])
@jwt_required()
def chat():

    # Récupération de l'identité depuis le JWT vérifié
    user_id = _get_user_id()

    if user_id is None:
        return jsonify({
            "error": "Identité utilisateur invalide."
        }), 401

    # Récupération du JSON
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Format JSON invalide."
        }), 400

    question = data.get("question")

    # Validation
    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "error": "Veuillez saisir une question."
        }), 400

    question = question.strip()

    if len(question) > 1000:
        return jsonify({
            "error": "La question est trop longue."
        }), 400

    # Indique s'il faut réinitialiser memoire_{user_id}.md
    # (défaut : False, et seule une vraie valeur booléenne est acceptée)
    new_conversation = data.get("new_conversation", False)

    if not isinstance(new_conversation, bool):
        return jsonify({
            "error": "Le champ new_conversation doit être un booléen."
        }), 400

    try:
        answer = ask_assistant(
            question=question,
            user_id=user_id,
            new_conversation=new_conversation
        )
        return jsonify({
            "answer": answer
        }), 200

    except Exception:

        logging.exception(
            "Erreur pendant l'exécution de l'assistant"
        )

        return jsonify({
            "error": "Une erreur est survenue pendant le traitement."
        }), 500


@assistant_bp.route("/reset", methods=["POST"])
@jwt_required()
def reset():
    """
    Efface la mémoire de l'utilisateur connecté (memoire_{user_id}.md).
    Appelée par le front à la déconnexion (RESET_ON_LOGOUT = True).
    """

    user_id = _get_user_id()

    if user_id is None:
        return jsonify({
            "error": "Identité utilisateur invalide."
        }), 401

    try:
        reset_memory(user_id)
        return jsonify({
            "message": "Mémoire réinitialisée."
        }), 200

    except Exception:

        logging.exception(
            "Erreur pendant la réinitialisation de la mémoire"
        )

        return jsonify({
            "error": "Une erreur est survenue pendant le traitement."
        }), 500