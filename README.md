# Document Assistant

A knowledge-transfer assistant for people joining a SharePoint, Power Platform and
Microsoft 365 team. Instead of digging through folders or asking a colleague every time,
a newcomer asks a question and gets an answer from the team's own documents, with the
page it came from. It starts with IT, and other departments can be added later, each
with its own folder of documents.

The knowledge base (in [static/documents](static/documents)) has 14 documents I wrote or
built myself:

- Power Platform Governance and Developer Best Practices
- A documentation template (prompt) for Power Platform solutions
- Prerequisites for deploying the CoE Starter Kit with Azure DevOps
- A runbook for a credential-tracking app I built with Power Apps and Power Automate
- Choosing canvas vs model-driven apps
- Limitations of PnP Modern Search
- Guides for a GlowText PCF control and a "Get All Lists" SPFx web part I built
- Three SharePoint / PowerShell scripts (Copy-PnPNavigation, UpdateSharingLinks and
  page-layout CSS), each with a guide

## Try it

<!-- Previous version: The app isn't online yet. Until then, run it yourself with the steps below. -->
<!-- Why changed: the app is now live on Streamlit Community Cloud. -->
Try it online: https://knowledge-transfer-assistant.streamlit.app/

The source links under each answer open the document only when you run the app
yourself (see below). Online they show the file and page, but the document returns
"File not found" because Streamlit Community Cloud doesn't serve file names with spaces.

## What it does

It answers questions from a set of documents, shows where each answer came from, and says so when the documents don't have the answer. Greetings like "hi" or "thanks" are answered directly, without searching the documents. Under each answer, "What the model was given" shows the system prompt, the question and the passages it was given.

## How well it works

My write-up is in [WRITEUP.md](WRITEUP.md). The scores from every version I tested are in [results.csv](results.csv).

## Run it yourself

You need a key for an AI model provider and a key from a free Pinecone account. Open the repository in a dev container, then run these in the terminal, one at a time:

```
python setup_check.py
python build_index.py
streamlit run streamlit_app.py
```

| Command | What it does |
| --- | --- |
| `python setup_check.py` | Asks for your keys, saves them in `.env`, and checks that each service responds. |
| `python build_index.py` | Reads the documents, cuts them into chunks, and stores them in Pinecone. |
| `streamlit run streamlit_app.py` | Opens the chat app. |

The starter's sample documents aren't in this repository. One check in `checks/check_milestone_1.py` reads `sample_documents/parking-permit-regulations.pdf`, so copy that file from the course starter before running it.

## Where an AI assistant helped

I used Claude Code, an AI coding assistant. I reviewed and approved every change and made the decisions.

- Milestone 1: cleaning pages, cutting chunks that keep sentences and tables whole, and reading hard pages with the model.
- Milestone 2: the recall and precision scores, and weighting keyword search in the hybrid merge.
- Milestone 3: labeling passages with their source, reading the model's JSON reply, and asking again when the reply can't be read.
- Milestone 4: the code checks for each answer.
- The app: the department picker, clickable sources, skipping the search for greetings, and the tabs under each answer.