import streamlit as st
import requests

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Mon Assistant IA",
    page_icon="🤖",
    layout="wide"
)

API_URL = "http://localhost:5000/api/assistant/"
RESET_URL = "http://localhost:5000/api/assistant/reset"

# Mettre à True une fois la route POST /api/assistant/reset créée côté Flask
# (efface le fichier memoire_{user_id}.md à la déconnexion)
RESET_ON_LOGOUT = False

REQUEST_TIMEOUT = 120

# --------------------------------------------------
# VERIFICATION AUTHENTIFICATION
# --------------------------------------------------

if "access_token" not in st.session_state:
    st.switch_page("chatbot.py")

token = st.session_state["access_token"]
user = st.session_state["user"]

HEADERS = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# --------------------------------------------------
# INITIALISATION DE L'ETAT
# --------------------------------------------------

# Historique affiché à l'écran
if "messages" not in st.session_state:
    st.session_state["messages"] = []

# True tant que le serveur n'a pas réinitialisé memoire_{user_id}.md
# pour la conversation en cours
if "new_conversation" not in st.session_state:
    st.session_state["new_conversation"] = True

# --------------------------------------------------
# FONCTIONS UTILITAIRES
# --------------------------------------------------


def start_new_conversation():
    """Vide l'historique affiché et demande un reset de la mémoire serveur."""
    st.session_state["messages"] = []
    st.session_state["new_conversation"] = True


def logout():
    """Déconnexion, avec effacement optionnel de la mémoire côté serveur."""
    if RESET_ON_LOGOUT:
        try:
            requests.post(RESET_URL, headers=HEADERS, timeout=10)
        except requests.exceptions.RequestException:
            pass  # on ne bloque pas la déconnexion
    st.session_state.clear()
    st.switch_page("chatbot.py")


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.title("🤖 Mon Assistant IA")

    st.write(f"Connecté en tant que : **{user['username']}**")
    st.caption(user["email"])

    st.divider()

    if st.button("➕ Nouvelle conversation", use_container_width=True):
        start_new_conversation()
        st.rerun()

    if st.button("🚪 Déconnexion", use_container_width=True):
        logout()

# --------------------------------------------------
# PAGE PRINCIPALE
# --------------------------------------------------

st.title("Mon Assistant IA")

st.write("Bienvenue ! Posez votre question à votre assistant intelligent.")

# --------------------------------------------------
# AFFICHAGE HISTORIQUE
# --------------------------------------------------

for message in st.session_state["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --------------------------------------------------
# ZONE DE SAISIE
# --------------------------------------------------

question = st.chat_input(
    "Posez votre question ici...",
    max_chars=1000
)

if question:

    # Affichage de la question utilisateur
    st.session_state["messages"].append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    # --------------------------------------------------
    # APPEL API FLASK
    # --------------------------------------------------

    payload = {
        "question": question,
        "new_conversation": st.session_state["new_conversation"]
    }

    with st.chat_message("assistant"):

        with st.spinner("Votre assistant réfléchit..."):

            try:

                response = requests.post(
                    API_URL,
                    json=payload,
                    headers=HEADERS,
                    timeout=REQUEST_TIMEOUT
                )

                # Token expiré ou invalide
                if response.status_code == 401:

                    st.session_state.clear()

                    st.error(
                        "Votre session a expiré. "
                        "Veuillez vous reconnecter."
                    )

                    st.switch_page("chatbot.py")

                elif response.status_code == 200:

                    data = response.json()
                    answer = data.get("answer", "")

                    if not answer:
                        answer = "L'assistant n'a retourné aucune réponse."

                    st.markdown(answer)

                    # Enregistrement de la réponse dans l'historique affiché
                    st.session_state["messages"].append({
                        "role": "assistant",
                        "content": answer
                    })

                    # La mémoire serveur est réinitialisée : on ne le
                    # redemande plus pour les messages suivants
                    st.session_state["new_conversation"] = False

                else:

                    try:
                        error = response.json().get(
                            "error",
                            "Une erreur est survenue."
                        )
                    except ValueError:
                        error = "Une erreur est survenue."

                    st.error(error)

            except requests.exceptions.Timeout:

                st.error("Le temps de réponse de l'assistant est dépassé.")

            except requests.exceptions.RequestException as e:

                st.error(f"Impossible de contacter l'API : {e}")