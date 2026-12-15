"""Pipeline step 3: embed.

You don't need to change this file.

Embedding turns a text into a vector: a list of numbers that stands for
its meaning. Two texts that mean similar things get vectors that are close
together, even when they use different words.

`python build_index.py` embeds every chunk once. Search by meaning embeds
each question, with the same model, so the two can be compared.

The call to the embedding model is in helpers/models.py.
"""

from helpers import models


def embed(texts: list[str]) -> list[list[float]]:
    """Turn each text into a vector. The vectors come back in the same order as the texts.

    To embed one question: embed([question])[0]
    """
    return models.embed(texts)
