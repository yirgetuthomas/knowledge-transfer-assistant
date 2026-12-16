"""The chat app for your document assistant.

Run it from the terminal:
    streamlit run streamlit_app.py

The app does no searching or answering itself. It calls answer_question in
assistant.py, the same function the tests use, so the assistant
you test is the one that is live.
"""

import streamlit as st

from assistant import answer_question
from helpers import config, pinecone_calls
from helpers.shapes import Answer  # New: to build the "coming soon" reply without calling the model
from pipeline.generate import build_prompt

settings = config.settings
st.title(settings.app_title)

# ---------- Is everything set up? ----------
missing = config.missing_values()
if missing:
    st.error(f"Missing: {', '.join(missing)}. In your dev container, run `python setup_check.py`. "
             "In the deployed app, add them to the app's Secrets.")
    st.stop()


@st.cache_data(ttl=600)
def index_problem():
    return pinecone_calls.check_embed_model()


problem = index_problem()
if problem:
    index_problem.clear()  # look again on the next reload, in case the index has been built since
    st.error(problem)
    st.stop()

# ---------- New: which department? ----------
# Why: each department will have its own knowledge base; only IT is ready today.
# The departments and their folders are listed in settings.toml under [departments].
departments = settings.departments
COMING_SOON = ("The {department} knowledge center is a work in progress and coming soon. "
               "For now, only IT is available.")

if "department" not in st.session_state:
    st.chat_message("assistant").write("Welcome! Which department are you joining?")
    choice = st.pills("Department", list(departments), label_visibility="collapsed")
    if not choice:
        st.stop()  # wait until the user picks one
    st.session_state.department = choice
    st.rerun()

# New: let the user switch department. That clears the chat and asks again.
if st.sidebar.button(f"Department: {st.session_state.department} (change)"):
    st.session_state.clear()
    st.rerun()

# ---------- This chat's history ----------
if "turns" not in st.session_state:
    st.session_state.turns = []


def place(item):
    """A chunk or source as text, like "rules.pdf, page 2" or "rules.pdf, pages 2-3"."""
    if item.last_page and item.last_page > item.first_page:
        return f"{item.source}, pages {item.first_page}-{item.last_page}"
    return f"{item.source}, page {item.first_page}"


def show_turn(turn):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant"):
        st.write(turn["answer"].text)
        if turn["answer"].sources:
            st.caption("Sources: " + ", ".join(place(s) for s in turn["answer"].sources))
        # Previous version, kept for reference:
        # with st.expander("What the model was given"):
        #     for message in build_prompt(turn["question"], turn["chunks"]):
        #         st.markdown(f"**{message['role']}**")
        #         st.text(message["content"])
        # New: only show this when the model was actually called (not for "coming soon").
        if turn["chunks"]:
            with st.expander("What the model was given"):
                for message in build_prompt(turn["question"], turn["chunks"]):
                    st.markdown(f"**{message['role']}**")
                    st.text(message["content"])


for turn in st.session_state.turns:
    show_turn(turn)

if len(st.session_state.turns) >= settings.max_questions_per_visit:
    st.info("You've reached the question limit for this chat. Thanks for trying it out!")
    st.stop()

# ---------- A new question ----------
# Each question is answered by itself. The assistant does not see the
# earlier questions in the chat.
question = st.chat_input("Ask a question about the documents")
if question:
    try:
        # Previous version, kept for reference:
        # with st.spinner("Searching the documents..."):
        #     answer, chunks = answer_question(question)
        # New: only a department with a documents folder (today: IT) searches and calls the model.
        # Why: other departments have no documents yet, so any answer would be wrong or invented.
        department = st.session_state.department
        if departments[department]:
            with st.spinner("Searching the documents..."):
                answer, chunks = answer_question(question)
        else:
            answer, chunks = Answer(text=COMING_SOON.format(department=department), covered=False), []
    except (Exception, SystemExit) as error:
        st.chat_message("user").write(question)
        st.error(f"Couldn't get an answer: {error}")
        st.stop()
    turn = {"question": question, "answer": answer, "chunks": chunks}
    st.session_state.turns.append(turn)
    show_turn(turn)
