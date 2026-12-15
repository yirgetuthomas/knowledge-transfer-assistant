"""Calls to the AI models: chat, embeddings, reranking and the judge.

You don't need to change this file. The functions you will use are:

    chat(messages)            send a list of messages, get the reply text back
    judge_chat(messages)      the same, but to the judge model (Milestone 4)
    embed(texts)              turn a list of texts into a list of vectors
    rerank(question, texts)   score how well each text answers the question

Each one retries when a call fails in a way that waiting can fix, as in
Project 1. Each one also counts what it used: tokens in `usage` and
requests in `requests`. Every request to a model costs money, so a test
run reports both.
"""

import time

import openai

from helpers import config

MAX_TRIES = 3
TIMEOUT_SECONDS = 60
EMBED_BATCH_SIZE = 64  # how many texts go to the embedding model in one call

# Token counts since the program started (or since reset_usage was called).
usage = {"input_tokens": 0, "output_tokens": 0, "embedding_tokens": 0, "rerank_tokens": 0,
         "judge_input_tokens": 0, "judge_output_tokens": 0}

# How many requests went to each kind of model, counted the same way.
requests = {"chat": 0, "embedding": 0, "rerank": 0, "judge": 0}

ERRORS_WORTH_A_RETRY = (openai.RateLimitError, openai.InternalServerError, openai.APITimeoutError,
                        openai.APIConnectionError)


def reset_usage() -> None:
    for name in usage:
        usage[name] = 0
    for name in requests:
        requests[name] = 0


def costs() -> dict[str, float]:
    """The estimated cost of each kind of model in US dollars, using the prices in settings.toml."""
    s = config.settings
    million = 1_000_000
    return {
        "chat": (usage["input_tokens"] * s.price_per_million_input_tokens
                 + usage["output_tokens"] * s.price_per_million_output_tokens) / million,
        "embedding": usage["embedding_tokens"] * s.price_per_million_embedding_tokens / million,
        "rerank": usage["rerank_tokens"] * s.price_per_million_rerank_tokens / million,
        "judge": (usage["judge_input_tokens"] * s.price_per_million_judge_input_tokens
                  + usage["judge_output_tokens"] * s.price_per_million_judge_output_tokens) / million,
    }


def estimate_cost() -> float:
    """The estimated cost of everything counted so far, in US dollars."""
    return sum(costs().values())


def _with_retries(call):
    for attempt in range(1, MAX_TRIES + 1):
        try:
            return call()
        except ERRORS_WORTH_A_RETRY as error:
            if attempt == MAX_TRIES:
                raise
            wait_seconds = 2 ** (attempt - 1)  # 1 second, then 2
            print(f"   Try {attempt} of {MAX_TRIES} failed ({type(error).__name__}). Waiting {wait_seconds}s.")
            time.sleep(wait_seconds)


def _chat_client() -> openai.OpenAI:
    return openai.OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL,
                         timeout=TIMEOUT_SECONDS, max_retries=0)


def _embed_client() -> openai.OpenAI:
    return openai.OpenAI(api_key=config.EMBED_API_KEY, base_url=config.EMBED_BASE_URL,
                         timeout=TIMEOUT_SECONDS, max_retries=0)


def chat(messages: list[dict], max_tokens: int | None = None, **options) -> str:
    """Send messages to the chat model and return the reply text.

    `messages` is the same list of {"role": ..., "content": ...} dictionaries
    you used in Project 1. It uses LLM_MODEL from .env. Extra options (like
    response_format) are passed straight to the provider.
    """
    return _send(config.LLM_MODEL, messages, max_tokens, options, counted_as="chat")


def judge_chat(messages: list[dict], max_tokens: int | None = None, **options) -> str:
    """Send messages to the judge model and return the reply text.

    The same as chat, but it uses JUDGE_MODEL from .env (the chat model,
    when JUDGE_MODEL is blank), and its tokens and requests are counted
    apart from the chat model's, so you can see what scoring costs.
    """
    return _send(config.JUDGE_MODEL, messages, max_tokens, options, counted_as="judge")


def _send(model: str, messages: list[dict], max_tokens: int | None, options: dict, counted_as: str) -> str:
    response = _with_retries(lambda: _chat_client().chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens or config.settings.max_reply_tokens,
        **options,
    ))
    requests[counted_as] += 1
    prefix = "judge_" if counted_as == "judge" else ""
    if response.usage:
        usage[prefix + "input_tokens"] += response.usage.prompt_tokens or 0
        usage[prefix + "output_tokens"] += response.usage.completion_tokens or 0
    if not response.choices:
        return ""
    return response.choices[0].message.content or ""


def embed(texts: list[str]) -> list[list[float]]:
    """Turn each text into a vector: a list of numbers that stands for its meaning.

    The vectors come back in the same order as the texts.
    """
    vectors = []
    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        batch = texts[start:start + EMBED_BATCH_SIZE]
        response = _with_retries(lambda: _embed_client().embeddings.create(
            model=config.EMBED_MODEL,
            input=batch,
            encoding_format="float",  # plain numbers; not every provider supports the default
        ))
        requests["embedding"] += 1
        # Providers don't always send results back in order, so sort by each
        # row's index. Some providers leave the index off a row; for those
        # rows, use the position the row arrived in.
        numbered = [(row.index if row.index is not None else position, row)
                    for position, row in enumerate(response.data)]
        vectors += [list(row.embedding) for _, row in sorted(numbered, key=lambda pair: pair[0])]
        reported = getattr(response, "usage", None)
        if reported:
            usage["embedding_tokens"] += getattr(reported, "total_tokens", 0) or 0
    if len(vectors) != len(texts):
        raise RuntimeError(f"Sent {len(texts)} texts to the embedding model and got {len(vectors)} vectors back.")
    return vectors


def rerank(question: str, texts: list[str]) -> list[float]:
    """Score how well each text answers the question. Higher is better.

    A reranker is a model that reads the question and one text together and
    judges how well they match. That is slower than comparing vectors, so
    it is used on a short list that a search has already found.

    The scores come back in the same order as the texts. Uses RERANK_MODEL
    from .env, with the chat provider's key and address.
    """
    if not config.RERANK_MODEL:
        raise SystemExit("❌ RERANK_MODEL is not set in .env.\n"
                         "   Add a line like this to .env: RERANK_MODEL=qwen/qwen3-reranker-8b")
    try:
        reply = _with_retries(lambda: _chat_client().post("/rerank", cast_to=object, body={
            "model": config.RERANK_MODEL, "query": question, "documents": texts}))
    except openai.NotFoundError:
        raise SystemExit(f"❌ Your chat provider has no reranker at {config.LLM_BASE_URL.rstrip("/")}/rerank.\n"
                         f"   Use hybrid search in search_improved instead.")
    requests["rerank"] += 1
    scores = [0.0] * len(texts)
    for row in reply["results"]:
        scores[row["index"]] = row["relevance_score"]
    reported = reply.get("usage") or {}
    usage["rerank_tokens"] += reported.get("total_tokens", 0) or 0
    return scores
