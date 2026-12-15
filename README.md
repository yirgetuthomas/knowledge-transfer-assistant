# Document Assistant

*Replace this paragraph with two or three sentences of your own: what your documents are, and who would ask your assistant questions about them.*

This repository begins as the starter for Project 2 of the AI Engineer Bootcamp. The project instructions are in [project_2_instructions.md](project_2_instructions.md). This README is yours. Replace the text in *italics* as your project takes shape, then delete this paragraph.

## Try it

*Add the link to your app once it is online.*

## What it does

It answers questions from a set of documents, shows where each answer came from, and says so when the documents don't have the answer.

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

## Where an AI assistant helped

*Add a line here for each part an AI coding assistant helped you build.*
