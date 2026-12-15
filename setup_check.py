"""Setup check: confirms your dev container can reach everything the project uses.

    python setup_check.py                    first time, or to check again
    python setup_check.py --new-key          replace your saved model key
    python setup_check.py --new-pinecone-key replace your saved Pinecone key
    python setup_check.py --switch           change provider or models

It checks three services, in order:

    1. the chat model       answers questions (the same setup as Project 1)
    2. the embedding model  turns text into vectors for search
    3. Pinecone             stores the vectors

The values are saved in the .env file at the top of the repository. That
file is the one place to change them:

    LLM_API_KEY, LLM_BASE_URL, LLM_MODEL       the chat model
    EMBED_MODEL                                the embedding model
    EMBED_API_KEY, EMBED_BASE_URL              only if embeddings come from a different provider
    PINECONE_API_KEY                           your Pinecone key
"""

import os
import sys
from getpass import getpass
from urllib.parse import urlparse

import openai
from dotenv import dotenv_values, set_key

ENV_FILE = ".env"

# Used only when .env has no value yet. To change provider, change .env
# (or run this file with --switch). Do not edit these lines.
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "google/gemma-4-26b-a4b-it:floor"
# Embedding model names are different at every provider.
DEFAULT_EMBED_MODELS = {
    "openrouter.ai": "qwen/qwen3-embedding-8b",
    "generativelanguage.googleapis.com": "gemini-embedding-2",
}
PASTE_NOTE = "(Nothing appears while you paste. That's normal.)"


def stop(message):
    print(f"❌ {message}")
    sys.exit(1)


def save(name, value):
    set_key(ENV_FILE, name, value, quote_mode="never")


def ask_for_key(prompt):
    print(f"{prompt} {PASTE_NOTE}")
    key = getpass("Key: ").strip()
    if not key:
        stop("No key entered. Run this again and paste the key before pressing Enter.")
    return key


saved = dotenv_values(ENV_FILE)
switching = "--switch" in sys.argv

# ---------- 1. The chat model ----------
base_url = saved.get("LLM_BASE_URL") or DEFAULT_BASE_URL
model = saved.get("LLM_MODEL") or DEFAULT_MODEL
if switching:
    print("Changing provider. Press Enter to keep the value shown in [brackets].")
    base_url = input(f"Base URL [{base_url}]: ").strip() or base_url
    model = input(f"Chat model [{model}]: ").strip() or model
if not base_url.startswith("http"):
    stop(f"A base URL starts with https:// and this one doesn't: {base_url}")
if switching or not saved.get("LLM_BASE_URL") or not saved.get("LLM_MODEL"):
    save("LLM_BASE_URL", base_url)
    save("LLM_MODEL", model)
    print("✅ Base URL and chat model saved to .env.")
provider = urlparse(base_url).hostname

key = saved.get("LLM_API_KEY")
if switching and key:
    print(f"Paste your key for {provider} and press Enter, or press Enter alone to keep the saved key. {PASTE_NOTE}")
    key = getpass("Key: ").strip() or key
    save("LLM_API_KEY", key)
elif not key or "--new-key" in sys.argv:
    key = ask_for_key("Paste your model API key and press Enter. It is the same kind of key you used in Project 1.")
    save("LLM_API_KEY", key)
    print("✅ Key saved to .env. Git ignores this file, so it never gets uploaded.")
print(f"✅ Using the model key saved in .env (ends in ...{key[-4:]})")

SAME_PROVIDER = "The key, the base URL and the model in .env must all come from the same provider."
SWITCH = "To change them, run: python setup_check.py --switch"


def fixes(provider, model):
    """What to tell you for each kind of error a provider can send back."""
    return {
        401: f"{provider} didn't accept the key. Copy it again and run: python setup_check.py --new-key\n   Is the key from a different provider? {SWITCH}",
        402: f"The key is out of credit or hit its spending limit. Class key: tell your instructor. Your own key: add credit at {provider}.",
        403: f"This key isn't allowed to use {model}. Tell your instructor.",
        404: f"{provider} doesn't recognize the model {model}, or the base URL is wrong.\n   Model names are different at every provider. {SWITCH}",
        429: "The model is busy right now. Wait a minute and run this again.",
    }


def explain(error, provider, model):
    if isinstance(error, openai.APIConnectionError):
        return f"Couldn't reach {provider}. Check your internet connection and the base URL in .env, then run this again."
    if isinstance(error, openai.APIStatusError):
        return fixes(provider, model).get(
            error.status_code,
            f"{provider} returned an error. {SAME_PROVIDER}\n   {SWITCH}\n   If they already match, tell your instructor: {error}")
    return f"Something unexpected went wrong. Tell your instructor: {type(error).__name__}: {error}"


print(f"Sending a test message to {model} at {provider} ...")
try:
    response = openai.OpenAI(base_url=base_url, api_key=key).chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Reply with exactly one word: ready"}],
        max_tokens=50,
    )
except Exception as error:
    stop(explain(error, provider, model))
reply = response.choices[0].message.content if response.choices else ""
if not reply:
    stop("The model sent back an empty reply. Tell your instructor.")
print(f'✅ The chat model replied: "{reply.strip()}"')

# ---------- 2. The embedding model ----------
embed_base_url = saved.get("EMBED_BASE_URL") or ""
embed_key = saved.get("EMBED_API_KEY") or ""
embed_model = saved.get("EMBED_MODEL") or ""
if switching:
    print("Embeddings can come from the same provider as the chat model, or a different one.")
    embed_base_url = input(f"Embedding base URL (press Enter to use {embed_base_url or base_url}): ").strip() or embed_base_url
    if embed_base_url and embed_base_url != base_url:
        print(f"Paste your key for {urlparse(embed_base_url).hostname}, or press Enter to keep the saved one. {PASTE_NOTE}")
        embed_key = getpass("Key: ").strip() or embed_key
    else:
        embed_base_url = embed_key = ""
    save("EMBED_BASE_URL", embed_base_url)
    save("EMBED_API_KEY", embed_key)
embed_provider = urlparse(embed_base_url or base_url).hostname
suggested = embed_model or DEFAULT_EMBED_MODELS.get(embed_provider, "")
if switching or not embed_model:
    if switching or not suggested:
        if not suggested:
            print(f"I don't know the name of an embedding model at {embed_provider}. Look on their models page for one.")
        embed_model = input(f"Embedding model [{suggested}]: ").strip() or suggested
    else:
        embed_model = suggested
    if not embed_model:
        stop("No embedding model entered. Run this again when you have its name.")
    save("EMBED_MODEL", embed_model)
    print(f"✅ Embedding model saved to .env: {embed_model}")

print(f"Sending a test sentence to {embed_model} at {embed_provider} ...")
try:
    response = openai.OpenAI(base_url=embed_base_url or base_url, api_key=embed_key or key).embeddings.create(
        model=embed_model, input=["Where can I park during a snow emergency?"], encoding_format="float")
    dimension = len(response.data[0].embedding)
except Exception as error:
    message = explain(error, embed_provider, embed_model)
    stop(f"{message}\n   Not every provider has embedding models. If yours doesn't, you can get embeddings "
         f"from a different provider: {SWITCH}")
print(f"✅ The embedding model works. Each text becomes a list of {dimension} numbers.")

# ---------- 3. Pinecone ----------
pinecone_key = saved.get("PINECONE_API_KEY")
if not pinecone_key or "--new-pinecone-key" in sys.argv:
    pinecone_key = ask_for_key("Paste your Pinecone API key and press Enter. Find it at app.pinecone.io under API keys.")
    save("PINECONE_API_KEY", pinecone_key)
    print("✅ Pinecone key saved to .env.")

print("Connecting to Pinecone ...")
os.environ.update({name: value for name, value in dotenv_values(ENV_FILE).items() if value})
from pinecone.errors import PineconeError, UnauthorizedError  # noqa: E402

from helpers import config, pinecone_calls  # noqa: E402

try:
    built_with = pinecone_calls.index_embed_model()
except UnauthorizedError:
    stop("Pinecone didn't accept the key. Copy it again and run: python setup_check.py --new-pinecone-key")
except PineconeError as error:
    stop(f"Couldn't reach Pinecone. Check your internet connection and run this again. If it keeps failing, "
         f"tell your instructor: {type(error).__name__}: {error}")
print(f"✅ Pinecone accepted the key (ends in ...{pinecone_key[-4:]})")

if built_with is None:
    print("ℹ️  Your documents aren't in Pinecone yet. Next step: python build_index.py")
elif built_with != config.EMBED_MODEL:
    print(f"⚠️  Your index was built with {built_with}, and EMBED_MODEL is now {config.EMBED_MODEL}.\n"
          "   Rebuild it before asking questions: python build_index.py")
else:
    print(f"✅ Your index {config.PINECONE_INDEX} is there, built with {built_with}.")

print("🎉 All set! Your dev container can reach the chat model, the embedding model and Pinecone.")
