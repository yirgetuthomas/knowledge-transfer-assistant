# Project 2: Document-Aware Chat Assistant

The AI Engineer Bootcamp, November 2026 cohort

This file has two parts. Part 1 is the project brief: the same text as the handout. Part 2 explains how to work in this repository.

## Part 1: The project brief

In this project you'll build a chat assistant that answers questions from a set of documents you choose. It shows where each answer came from, and it tells you when the documents don't have the answer. You'll also build the tests that measure how well it works. The project is introduced in Session 8 and due before Session 12 starts.

### Getting started

The starter repository comes out in Session 9. You'll create your own copy from a template, the same way you did for Project 1. There is nothing to install before then.

Before starting, do these three things:

1. **Choose your documents.** Collect 10 to 30 documents on a topic you know well. You need to know the topic, because you'll be the one deciding whether an answer is right. Include at least one PDF that has a table in it.
2. **Write 12 questions.** Write 10 questions your documents can answer. For each one, note the answer and where it is found: which document and which page. Then write 2 questions that sound related but that your documents can't answer.
3. **Create a free Pinecone account.** Pinecone is the service that will store your documents so your assistant can search them. Sign up at [pinecone.io](https://www.pinecone.io); the free plan is all you need. We'll set up the rest together in Session 9.

Your project repository is public, so only use documents you're allowed to share. Don't use anything confidential from an employer, or anything that contains other people's personal information.

Some ideas for documents: guides or reports published by a government agency, the rulebooks for a game or sport you follow, the documentation for a tool you use, or your own notes and writing.

Try to make your questions varied:

- A few that depend on an exact name, number, or code.
- A few worded differently from how the document says it.
- At least one whose answer is in a table.

The starter comes with a few sample documents so you can run it right away. They're for trying it out; your project uses your own documents.

### Overview

A model on its own can't answer questions about your documents, because it has never seen them. Your assistant fixes that. When someone asks a question, it searches your documents for the most relevant passages, gives those passages to the model along with the question, and shows the answer with its sources.

The starter runs on the first day, but it doesn't work well. Each part of it is a simple placeholder. In each milestone you replace one placeholder with a better version that you build, run the tests again, and see what happened to your score. Every test run adds a row to a results table, so by the end you have a record of what each change did.

You can write each part yourself, or direct an AI coding assistant to write it. Either way, each part comes with a check you can run to confirm it works, and you should be able to explain what your code does.

Skills you'll practice: preparing documents for search, searching by meaning with embeddings, measuring search quality, writing prompts that keep answers tied to their sources, getting structured data back from a model, and comparing two versions of a system with evidence.

Some of these terms will be new. Each one is taught in the session where its milestone starts.

### Milestones

Each milestone starts on the night we cover its skills. In class we'll work through a small example together. The milestone asks you to do the same kind of thing in your own project, on your own time.

| Milestone | Starts | What you build | Done when |
| --- | --- | --- | --- |
| 1. Documents | Session 9 | Clean up the text pulled from your documents and split it into chunks that keep paragraphs and tables whole. Each chunk records which document and page it came from. Read one PDF page that has a table by sending it through an AI model. | The checks pass, your own documents are loaded, and you've written one sentence on why your chunks are the size they are. |
| 2. Search | Session 9 | Search your chunks by meaning, using embeddings. Measure how good the search is, using your questions. Then add one improvement and measure again. | At least 10 of your questions are marked with where the answer is found, and your results table has a row from before the improvement and a row from after. |
| 3. Answers | Session 10 | Write the prompt so the assistant answers only from the passages it was given, lists its sources, and says when your documents don't cover a question. Have the reply come back as structured data that your code checks. | Your app shows sources and declines a question your documents can't answer. You've scored ten answers by hand, and for each wrong one you've noted whether the search missed the passage or the answer went wrong. |
| 4. Evaluation | Session 11 | Add checks that run in code, and a second AI model that scores answers the way you would. Compare its scores with your own. Then compare two versions of your assistant. | You've recorded how often the AI scorer agrees with you, your results table covers both versions, and you've written one paragraph on which version is better and why. |

We cover the ideas behind Milestone 1 in Session 8, so you can start it as soon as you have the starter.

An improvement that doesn't raise your score still counts. Report what you measured and say why you think it turned out that way.

### Submission

The project is due before class starts on the night of Session 12. To submit, post a link to your repository in the #project-showcase channel on Discord. I'll explain in Session 10 how to put your assistant online, so you can share a live link too.

Before you post, make sure you have everything on this list:

- [ ] Your assistant answers questions from your own documents, shows its sources, and declines a question your documents can't answer
- [ ] A repository with your code committed and pushed, containing:
  - [ ] Your questions, each with its answer and where the answer is found
  - [ ] Your results table, with a row for each version you tested
  - [ ] A one-page write-up covering what your documents are and who the assistant is for, how it scores, which of your two versions is better and why, where it still fails, and what you'd try next

If you're behind, post what you have. An assistant that answers from your documents with sources, a results table with at least two rows, and one paragraph on which version is better is still a measured project.

### Going further

These are optional, for anyone who finishes early and wants more:

- Let the user limit a question to one document.
- Handle follow-up questions that depend on earlier messages in the chat.
- Let the assistant search its own past conversations.

### Policies and help

Your repository is public, and so is your assistant once it's online. Keep your API key in the key file and out of your code, as in Project 1. I'll tell you in Session 9 roughly what the project costs to run.

AI tools are fine, and I expect you to use them. You can build every part of this project by directing an AI coding assistant. Run the check for each part, don't keep code you can't explain, and add a line to your README noting where an assistant helped.

If you get stuck, come to Saturday office hours or ask in Discord. If you miss a session, the recording and that night's example will get you caught up.

## Part 2: Working in this repository

### Words used in this project

| Word | What it means here |
| --- | --- |
| Chunk | A piece of a document, small enough to search and to give to the model. |
| Passage | A chunk, once it has been given to the model along with a question. |
| Embedding | A list of numbers that stands for the meaning of a piece of text. Texts with similar meanings get similar numbers. An embedding model makes them. |
| Pinecone | The online service that stores your chunks and their embeddings, and searches them. |
| Index | Your chunks as they are stored in Pinecone, ready to search. |
| Pipeline | The six steps from a document to an answer: parse, chunk, embed, store, retrieve, generate. |
| The tests | `python run_eval.py`. It asks the assistant every question in your questions file and scores the answers. One time through is a test run. |
| A check | A script in the `checks` folder. It confirms that the code for one milestone works. |

### Make your own copy and run it

1. On the starter's page on GitHub, click **Use this template**, then **Create a new repository**. Make it public.
2. Open your new repository in a Codespace (or your local dev container) and wait for it to finish setting up.
3. Run these in the terminal, one at a time:

```
python setup_check.py
python build_index.py
python run_eval.py --label "starter"
streamlit run streamlit_app.py
```

| Command | What it does |
| --- | --- |
| `python setup_check.py` | Asks for your keys, saves them in `.env`, and checks that the chat model, the embedding model and Pinecone all respond. |
| `python build_index.py` | Reads the documents, cuts them into chunks, and stores them in Pinecone. |
| `python run_eval.py --label "starter"` | Runs the tests: asks the assistant every question and adds one row of scores to `results.csv`. |
| `streamlit run streamlit_app.py` | Opens the chat app so you can ask questions yourself. |

You need two keys: the model key you used in Project 1, and a key from your free Pinecone account. Your Pinecone key is at [app.pinecone.io](https://app.pinecone.io), under API keys.

The first run uses three sample documents from a made-up city called Larkhaven, and 18 questions about them. Expect low scores. That is the starting point you will improve on.

A test run calls the models once for every question. It takes about a minute and costs a small amount each time.

### The files you change

The `pipeline` folder has one file for each step of the pipeline, plus two files that score the results.

| Milestone | Files | What you build there |
| --- | --- | --- |
| 1. Documents | `pipeline/parse.py` | Cleaning the text, reading a table page with a model |
| | `pipeline/chunk.py` | Cutting the pages into chunks |
| 2. Search | `pipeline/retrieve.py` | Search by meaning, one improvement |
| | `pipeline/score_search.py` | Scoring the search |
| 3. Answers | `pipeline/generate.py` | The prompt, sources, and declining when the documents don't cover a question |
| | `hand_scores.csv` | Your own scores for at least ten answers |
| 4. Evaluation | `pipeline/score_answers.py` | Checks in code and a second model that scores answers |
| | `WRITEUP.md` | Your write-up |

Two more files in that folder, `pipeline/embed.py` and `pipeline/store.py`, are steps you use but don't change.

The steps run in two places. `build_index.py` runs the first four, once: parse, chunk, embed, store. `assistant.py` runs the last two for every question: retrieve, then generate.

Each function in those files explains what to build and what the starter version does. Replace the inside of a function and keep its name, what it takes in and what it returns.

`settings.toml` holds the choices you can change without writing code, like the chunk size and which search to use.

The `helpers` folder holds code you use but don't need to change: the calls to the models, the calls to Pinecone, and the code that runs the tests. Read `helpers/shapes.py` once. It defines the kinds of data the project passes around: a page, a chunk, a source and an answer.

### After every change

1. If you changed your documents, `pipeline/parse.py`, `pipeline/chunk.py`, or the Milestone 1 settings, run `python build_index.py`.
2. Run `python run_eval.py --label "what you changed"`.
3. Compare the new row in `results.csv` with the one before it.
4. Open the newest file in the `runs` folder to read every answer and see which passages the assistant was given.

### What to do in each milestone

Each milestone has a check. A check prints one line for each part. Each line starts with ✅ or ❌, and a ❌ line says what to fix. Run it as often as you like.

**Milestone 1: Documents**

1. In `pipeline/parse.py`, build `clean_pages`. In `pipeline/chunk.py`, build `chunk_pages`.
2. In `pipeline/parse.py`, build `read_page_with_model`. Then, in `settings.toml`, add a page that has a table to `pages_to_read_with_model`.
3. Run `python checks/check_milestone_1.py`.
4. Switch to your own documents. The section "Using your own documents" below says how.
5. In `WRITEUP.md`, write one sentence on why your chunks are the size they are.

**Milestone 2: Search**

1. In your questions file, fill in the `sources` column for at least 10 questions.
2. In `pipeline/score_search.py`, build `retrieval_scores`. Run the tests. The recall and precision columns now have numbers.
3. In `pipeline/retrieve.py`, build `search_by_meaning`. In `settings.toml`, set `search_mode = "meaning"`. Run the tests. This is your row from before the improvement.
4. Build `search_improved`. Set `search_mode = "improved"`. Run the tests. This is your row from after.
5. Run `python checks/check_milestone_2.py`.

**Milestone 3: Answers**

1. In `pipeline/generate.py`, write `SYSTEM_PROMPT` and build `build_prompt`.
2. Build `read_reply`, then the second try in `generate_answer`.
3. Run the tests. Then open the app, and ask one question your documents answer and one they can't.
4. Score at least ten answers by hand. The section "Scoring answers by hand" below says how.
5. Run `python checks/check_milestone_3.py`.

**Milestone 4: Evaluation**

1. In `pipeline/score_answers.py`, add at least one check to `code_checks`.
2. Build `judge`.
3. Run `python compare_scores.py`. It records how often the judge agrees with your hand scores.
4. Compare two versions of your assistant. Run the tests on one version. Make one change, such as the search mode or the chunk size. Run the tests again with a new label.
5. Run `python checks/check_milestone_4.py`.
6. Fill in the rest of `WRITEUP.md`.

### What the scores mean

Every score is a share between 0 and 1: 0.80 means 80 out of 100. These are the columns of `results.csv`.

| Column | What it measures |
| --- | --- |
| `recall` | Of the places your questions file says the answers are, the share the search found. Blank until Milestone 2. |
| `precision` | Of the chunks the search returned, the share that came from one of those places. Blank until Milestone 2. |
| `phrase_match` | Of the questions your documents can answer, the share where the answer contains the expected phrase. |
| `declined_correctly` | Of the questions your documents can't answer, the share where the assistant said so. |
| `supported` | The share of answers the judge found supported by the passages. Blank until Milestone 4. |
| `answers_question` | The share of answers the judge found to respond to what was asked. Blank until Milestone 4. |
| `seconds`, `tokens`, `est_cost` | How long the test run took, how much text went to and from the models, and an estimate of the cost. The cost stays at 0 until you fill in the prices in `settings.toml`. |
| `settings` | The settings the test run used. |

Each test run also writes a file in the `runs` folder, with one row for each question.

| Column | What is in it |
| --- | --- |
| `answer` | What the assistant said. |
| `said_covered` | Whether the assistant said your documents cover the question. |
| `cited` | The sources the answer listed. |
| `expected_sources` | Where your questions file says the answer is. |
| `retrieved` | The file and page of each chunk the search returned. |
| `checks` | The result of each check in `code_checks`. |
| `judge` | The judge's scores and its reason. |
| `error` | What went wrong, when the assistant could not answer. |

### Scoring answers by hand

In Milestone 3 you read at least ten answers yourself and decide whether each one is correct. Your scores go in `hand_scores.csv`, one line for each answer.

1. Run `python run_eval.py --label "what you changed"`, then open the newest file in the `runs` folder.
2. For each answer, compare the `answer` column with the `expected_answer` column.
3. For a wrong answer, compare `retrieved` with `expected_sources`. If the page with the answer is not in `retrieved`, the search missed it. If the page is there, the answer went wrong.
4. Add a line to `hand_scores.csv`.

| Column | What goes in it |
| --- | --- |
| `run` | The name of the file in the `runs` folder, like `20261214-174201-my-label.csv`. |
| `id` | The question's id, like `q01`. |
| `correct` | `yes` or `no`. |
| `went_wrong` | Only when `correct` is `no`: `search` or `answer`. |
| `notes` | Optional. Anything you want to remember about this answer. |

Two finished lines look like this. Every line has all five values, each inside double quotes. An empty value is written as `""`.

```
"20261214-174201-my-label.csv","q01","yes","",""
"20261214-174201-my-label.csv","q03","no","search","the page with the fee table was not found"
```

### Comparing the judge with your hand scores

In Milestone 4 you build `judge` in `pipeline/score_answers.py`: a second AI model that scores each answer. It uses the model named `JUDGE_MODEL` in `.env`, with your chat provider's key and address. If `JUDGE_MODEL` is blank or missing, the judge uses your chat model. To use another model, add a line to `.env` like this:

```
JUDGE_MODEL=the-model-name
```

Once the judge is built, check how often it agrees with you:

```
python compare_scores.py
```

For each answer in `hand_scores.csv`, it asks your judge to score the same answer, using the same passages. The judge counts an answer as correct when it passes both scores. The script prints each answer where you and the judge disagree, with the judge's reasons, and adds a line to `judge_agreement.csv`. Questions your documents can't answer are left out.

Once the judge is built, a test run takes longer and costs more, because the judge reads every answer.

### Using your own documents

Switch during Milestone 1, once its check passes on the sample documents. Your hand scores in Milestone 3 point at test runs made with one questions file, so don't change `questions_file` after you start scoring.

1. Put your files in the `documents` folder. PDF, `.txt` and `.md` files work.
2. Write your questions in `questions.csv`. Use `sample_questions.csv` as a pattern: every value goes inside "double quotes".
3. In `settings.toml`, change `documents_folder` to `"documents"` and `questions_file` to `"questions.csv"`.
4. In `settings.toml`, change `pages_to_read_with_model` to name a page of your own that has a table, like `"my-file.pdf#3"`. A page from the sample documents no longer applies.
5. Run `python build_index.py`, then `python run_eval.py --label "my documents"`.

The columns in the questions file:

| Column | What goes in it |
| --- | --- |
| `id` | A short name for the question, like `q01`. |
| `question` | The question, as a person would ask it. |
| `expected_answer` | The right answer, in a sentence. |
| `expected_phrase` | Text a right answer must contain, exactly as written. Keep it short, like `$40` or `21 days`. |
| `sources` | Where the answer is found: the file name, a `#`, and the page number, like `rules.pdf#3`. If it takes two places, separate them with a semicolon. Leave it empty for a question your documents can't answer. |
| `notes` | Anything you want to remember about the question. Can be empty. |

Your repository is public, so only add documents you're allowed to share.

### Putting it online

1. Commit and push your work.
2. On Streamlit Community Cloud, create a new app from your repository. The main file is `streamlit_app.py`.
3. Open the app's settings and find Secrets. Copy these lines from your `.env` file into it, one per line. Put quotes around each value, like `LLM_MODEL = "the-model-name"`.

| Line | When to copy it |
| --- | --- |
| `LLM_API_KEY` | Always |
| `LLM_BASE_URL` | Always |
| `LLM_MODEL` | Always |
| `EMBED_MODEL` | Always |
| `PINECONE_API_KEY` | Always |
| `EMBED_API_KEY` | If it is in your `.env` file |
| `EMBED_BASE_URL` | If it is in your `.env` file |
| `PINECONE_INDEX` | If it is in your `.env` file |
| `RERANK_MODEL` | If your `search_improved` uses a reranker |

The app doesn't use `JUDGE_MODEL`. The judge only runs in your dev container, in `python run_eval.py` and `python compare_scores.py`. Leave it out.

When you're done, Secrets looks something like this, with your own values:

```
LLM_API_KEY = "your-key"
LLM_BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = "google/gemma-4-26b-a4b-it:floor"
EMBED_MODEL = "qwen/qwen3-embedding-8b"
PINECONE_API_KEY = "your-pinecone-key"
```

4. Save. If a required line is missing, the app says which one.

The app online reads your chunks from Pinecone. It never builds the index, so run `python build_index.py` in your dev container whenever your documents change. Then add the link to your app to your README.
