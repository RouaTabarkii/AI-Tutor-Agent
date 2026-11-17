from pathlib import Path

import streamlit as st

from generation import chat_ai

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
st.set_page_config(page_title="AI Tutor", page_icon="🎓", layout="centered")

UPLOAD_DIR = Path("uploaded_files")
UPLOAD_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# État de la session
# Streamlit relance tout ce fichier à chaque interaction : ce qui doit
# survivre d'un message à l'autre doit être rangé dans st.session_state.
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []  # [{"role": "user"|"assistant", "content": str}]
if "file_path" not in st.session_state:
    st.session_state.file_path = None
if "file_name" not in st.session_state:
    st.session_state.file_name = None

# ---------------------------------------------------------------------------
# Barre latérale : upload du PDF
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Ton cours")
    uploaded = st.file_uploader("Upload un PDF", type="pdf")

    if uploaded is not None and uploaded.name != st.session_state.file_name:
        path = (UPLOAD_DIR / uploaded.name).resolve()
        path.write_bytes(uploaded.getbuffer())
        st.session_state.file_path = str(path)
        st.session_state.file_name = uploaded.name
        st.session_state.messages = []  # nouveau document : on repart de zéro

    if st.session_state.file_name:
        st.success(f"Document : {st.session_state.file_name}")
    else:
        st.info("Aucun document chargé.")

    if st.button("Effacer la conversation"):
        st.session_state.messages = []
        st.rerun()

# ---------------------------------------------------------------------------
# Page principale
# ---------------------------------------------------------------------------
st.title("Your AI Tutor")
st.write("Pose des questions sur ton document de cours.")

# Réaffiche l'historique (sinon il disparaît à chaque relance du script)
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

user_input = st.chat_input("Écris ta question ici...")

if user_input:
    if st.session_state.file_path is None:
        st.warning("Upload d'abord un PDF dans la barre latérale.")
    else:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)

        with st.spinner("Le tuteur réfléchit..."):
            response = chat_ai(user_input, st.session_state.file_path)

        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.write(response)