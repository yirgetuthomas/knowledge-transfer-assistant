"""The chat app for your document assistant.

Run it from the terminal:
    streamlit run streamlit_app.py

The app does no searching or answering itself. It calls answer_question in
assistant.py, the same function the tests use, so the assistant
you test is the one that is live.
"""

# import shutil  # previous version: copied the documents into static/docs (no longer needed)
from urllib.parse import quote  # new: makes file names with spaces safe inside a link

import streamlit as st

from assistant import answer_question
from helpers import config, pinecone_calls
from helpers.shapes import Answer  # to build the "coming soon" reply without calling the model
# Previous version: from pipeline.generate import build_prompt
# Why changed: small talk is answered directly (generate_answer with no passages),
# after is_small_talk decides that no search is needed.
from pipeline.generate import build_prompt, generate_answer, is_small_talk

settings = config.settings

# ---------- New: page look and feel ----------
# Why: a branded header, a narrower centred layout and hidden Streamlit chrome
# make the app look like a finished product instead of a demo.
st.set_page_config(page_title=settings.app_title, page_icon="💼", layout="centered")
st.markdown("""
<style>
  #MainMenu, footer {visibility: hidden;}
  /* Previous version: .block-container {max-width: 820px; padding-top: 2rem;} */
  /* Why changed: 2rem let the toolbar cover the first line (e.g. the loading message). */
  .block-container {max-width: 820px; padding-top: 4rem;}
  .hero {padding: 1.4rem 1.6rem; border-radius: 14px; margin-bottom: 1.2rem; color: white;
         background: linear-gradient(135deg, #1f3b73, #2e6bd1);}
  .hero h1 {font-size: 1.8rem; margin: 0; padding: 0; color: white;}
  .hero p {margin: .35rem 0 0; opacity: .9;}
</style>
""", unsafe_allow_html=True)


def hero(title, subtitle):
    """The blue header band at the top of every screen."""
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


# Previous version, kept for reference:
# st.title(settings.app_title)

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


# ---------- Documents are openable from the sources ----------
# Sources are clickable links that open the document at the cited page.
# Streamlit only serves files from the "static" folder next to this app (turned on
# in .streamlit/config.toml), so the documents live in static/documents and
# settings.toml points documents_folder there. No copying needed.
# Previous version, kept for reference (copied the documents at startup):
# @st.cache_resource  # runs once per app start, not on every click
# def publish_documents():
#     """Copy the documents into static/docs, the folder Streamlit serves files from."""
#     shutil.copytree(config.ROOT / settings.documents_folder, config.ROOT / "static" / "docs", dirs_exist_ok=True)
#
#
# publish_documents()
# Why changed: one copy of the documents, the same locally and on Community Cloud.

# ---------- Which department? ----------
# Each department will have its own knowledge base; only IT is ready today.
# The departments and their folders are listed in settings.toml under [departments].
departments = settings.departments
# New: an icon per department, only for looks. A department not listed gets 🏢.
# Previous version: ICONS = {"IT": "💻", "HR": "🤝", "Finance": "💰", "Operations": "⚙️", "Sales": "📈"}
# Why changed: added the new Research & Development department.
ICONS = {"IT": "💻", "HR": "🤝", "Finance": "💰", "Operations": "⚙️", "Sales": "📈",
         "Research & Development": "🔬"}
COMING_SOON = ("The {department} knowledge center is a work in progress and coming soon. "
               "For now, only IT is available.")
# New: shown once, as the first message of the chat, never inside the answers.
WELCOME = ("**Welcome to the {department} team!** 👋 I'm your {department} knowledge assistant. "
           "Ask me anything about our {department} processes, tools and documentation, "
           "and I'll answer from the team's knowledge base and show you the sources.")
WELCOME_SOON = ("**Welcome to the {department} team!** 👋 The {department} knowledge base is still "
                "being built, so I can't answer questions yet. It's coming soon!")

# Previous version, kept for reference:
# if "department" not in st.session_state:
#     st.chat_message("assistant").write("Welcome! Which department are you joining?")
#     choice = st.pills("Department", list(departments), label_visibility="collapsed")
#     if not choice:
#         st.stop()  # wait until the user picks one
#     st.session_state.department = choice
#     st.rerun()
# Why changed: one card per department, with an icon and its status, instead of plain pills.
if "department" not in st.session_state:
    hero(settings.app_title, "Your onboarding assistant. Pick the team you're joining to get started.")
    columns = st.columns(3)
    for i, (name, folder) in enumerate(departments.items()):
        # Previous version: with columns[i % 3].container(border=True):
        # Why changed: a long name like "Research & Development" wraps to two lines and
        # made its card taller. A fixed height keeps every card the same size.
        with columns[i % 3].container(border=True, height=230):
            st.markdown(f"### {ICONS.get(name, '🏢')} {name}")
            st.caption("✅ Available" if folder else "🕓 Coming soon")
            if st.button("Select", key=f"pick-{name}", use_container_width=True,
                         type="primary" if folder else "secondary"):
                st.session_state.department = name
                st.rerun()
    st.stop()  # wait until the user picks one

department = st.session_state.department
ready = bool(departments[department])  # True when the department has a documents folder

# Previous version, kept for reference:
# if st.sidebar.button(f"Department: {st.session_state.department} (change)"):
#     st.session_state.clear()
#     st.rerun()
# Why changed: a tidier sidebar with the department, a "New chat" button and a "Change" button.
with st.sidebar:
    st.markdown(f"## {ICONS.get(department, '🏢')} {department}")
    st.caption("Knowledge base ready" if ready else "Knowledge base coming soon")
    if st.button("🗨️ New chat", use_container_width=True):
        st.session_state.turns = []  # keeps the department, clears the questions
        st.rerun()
    if st.button("🔄 Change department", use_container_width=True):
        st.session_state.clear()  # back to the department cards
        st.rerun()

hero(f"{ICONS.get(department, '🏢')} {department} {settings.app_title}",
     "Answers come only from the team's documents, with sources.")

# ---------- This chat's history ----------
if "turns" not in st.session_state:
    st.session_state.turns = []


def place(item):
    """A chunk or source as text, like "rules.pdf, page 2" or "rules.pdf, pages 2-3"."""
    if item.last_page and item.last_page > item.first_page:
        return f"{item.source}, pages {item.first_page}-{item.last_page}"
    return f"{item.source}, page {item.first_page}"


def link(item):
    """A source as a clickable link that opens the document at its page.

    #page=N tells the browser's PDF viewer which page to open; text files just open at the top.
    """
    # Previous version: return f"[{place(item)}](app/static/docs/{quote(item.source)}#page={item.first_page})"
    # Why changed: the documents now live in static/documents, served at app/static/documents.
    return f"[{place(item)}](app/static/documents/{quote(item.source)}#page={item.first_page})"


def show_turn(turn):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant"):
        st.write(turn["answer"].text)
        if turn["answer"].sources:
            # Previous version: st.caption("Sources: " + ", ".join(place(s) for s in turn["answer"].sources))
            # Previous version: st.caption("📄 Sources: " + " · ".join(place(s) for s in turn["answer"].sources))
            # Why changed: each source is now a link that opens the document at the cited page.
            st.caption("📄 Sources: " + " · ".join(link(s) for s in turn["answer"].sources))
        # Previous version, kept for reference:
        # # Only shown when the model was actually called (not for "coming soon").
        # if turn["chunks"]:
        #     with st.expander("What the model was given"):
        #         for message in build_prompt(turn["question"], turn["chunks"]):
        #             st.markdown(f"**{message['role']}**")
        #             st.text(message["content"])
        # Why changed: the question was buried at the end, after the passages.
        # Tabs show it next to the system prompt; no Passages tab when nothing was searched.
        # Shown whenever the model answered (not for "coming soon"), including small talk.
        if turn.get("called_model", bool(turn["chunks"])):
            with st.expander("What the model was given"):
                system, user = build_prompt(turn["question"], turn["chunks"])
                names = ["System prompt", "Question"] + (["Passages"] if turn["chunks"] else [])
                tabs = st.tabs(names)
                tabs[0].text(system["content"])
                tabs[1].text(turn["question"])
                if turn["chunks"]:
                    # The passages exactly as sent: the user message without the question at its end.
                    tabs[2].text(user["content"].removesuffix(turn["question"]).rstrip())


# New: the welcome is always the first message, so it appears once per chat, not in every answer.
st.chat_message("assistant").markdown((WELCOME if ready else WELCOME_SOON).format(department=department))

for turn in st.session_state.turns:
    show_turn(turn)

if len(st.session_state.turns) >= settings.max_questions_per_visit:
    st.info("You've reached the question limit for this chat. Click **New chat** to start again.")
    st.stop()

# ---------- A new question ----------
# Each question is answered by itself. The assistant does not see the
# earlier questions in the chat.
# Previous version: question = st.chat_input("Ask a question about the documents")
question = st.chat_input(f"Ask the {department} assistant a question…")
if question:
    try:
        # Only a department with a documents folder (today: IT) searches and calls the model.
        # Other departments have no documents yet, so any answer would be wrong or invented.
        # Previous version, kept for reference:
        # if ready:
        #     with st.spinner("Searching the documents..."):
        #         answer, chunks = answer_question(question)
        # Why changed: small talk ("hi", "thanks") ran a search for nothing and showed
        # unrelated passages. Now only real questions search the knowledge base.
        if ready:
            if is_small_talk(question):
                with st.spinner("Thinking..."):
                    answer, chunks = generate_answer(question, []), []
            else:
                with st.spinner("Searching the documents..."):
                    answer, chunks = answer_question(question)
        else:
            answer, chunks = Answer(text=COMING_SOON.format(department=department), covered=False), []
    except (Exception, SystemExit) as error:
        st.chat_message("user").write(question)
        st.error(f"Couldn't get an answer: {error}")
        st.stop()
    # Previous version: turn = {"question": question, "answer": answer, "chunks": chunks}
    # Why changed: called_model records that the model answered, even with no passages,
    # so the "What the model was given" panel still shows for small talk.
    turn = {"question": question, "answer": answer, "chunks": chunks, "called_model": ready}
    st.session_state.turns.append(turn)
    show_turn(turn)
