"""
SAARTHI semantic lexicon
=========================
Builds a lightweight word-relatedness graph from the multilingual
word-similarity datasets (Hindi + Marathi word-pair benchmarks, scored
0-10 by human raters). This is what lets SAARTHI understand informal,
natural queries such as:

    "Mujhe farmer scheme chahiye"
    "शेतकऱ्यांसाठी योजना कोणती?"

without needing a heavyweight downloaded embedding model. We are not
using these datasets as scheme knowledge (that lives in
knowledge_base/schemes.json) -- only as a relatedness signal between
everyday words, which we use to expand a user's query with related
terms before matching it against scheme keywords in the RAG retriever.

Each dataset row is: (word_a, word_b, human_similarity_score in 0-10).
We keep pairs scoring >= SIM_THRESHOLD as "related" edges in an
undirected graph. At query time, every content word in the user's
message is expanded with its related neighbours (capped) so that a
query like "पीक विमा" still finds a scheme keyworded "शेती नुकसान"
if the dataset links them, and so informal synonyms don't dead-end
the retriever.
"""

from __future__ import annotations

import csv
import os
from collections import defaultdict
from functools import lru_cache

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "similarity")
SIM_THRESHOLD = 6.5  # only keep strongly-related pairs as expansion edges
MAX_NEIGHBOURS = 4    # cap expansion fan-out per word to avoid query drift


def _parse_file(path: str, delimiter: str):
    pairs = []
    if not os.path.exists(path):
        return pairs
    with open(path, encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=delimiter)
        for row in reader:
            row = [c.strip() for c in row if c.strip() != ""]
            if len(row) < 3:
                continue
            w1, w2, score = row[0], row[1], row[2]
            try:
                score = float(score)
            except ValueError:
                continue
            pairs.append((w1, w2, score))
    return pairs


@lru_cache(maxsize=1)
def build_graph():
    """Returns {lang: {word: set(related_words)}} built from the datasets."""
    graph = {
        "hi": defaultdict(set),
        "mr": defaultdict(set),
    }
    sources = {
        "hi": os.path.join(DATA_DIR, "hi.tsv"),
        "mr": os.path.join(DATA_DIR, "mr.tsv"),
    }
    for lang, path in sources.items():
        for w1, w2, score in _parse_file(path, ","):
            if score >= SIM_THRESHOLD and w1 != w2:
                graph[lang][w1].add(w2)
                graph[lang][w2].add(w1)
    return graph


def expand_terms(words, lang):
    """Given a list of words, return the original words plus related
    terms from the relatedness graph (deduped, fan-out capped)."""
    graph = build_graph().get(lang, {})
    expanded = list(words)
    for w in words:
        neighbours = list(graph.get(w, []))[:MAX_NEIGHBOURS]
        expanded.extend(neighbours)
    # dedupe while preserving order
    seen = set()
    out = []
    for w in expanded:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out


def relatedness(word_a: str, word_b: str, lang: str) -> float:
    """Rough 0-1 relatedness of two words in a language, from the graph
    (1.0 if identical, 0.6 if a direct related edge, else 0)."""
    if word_a == word_b:
        return 1.0
    graph = build_graph().get(lang, {})
    if word_b in graph.get(word_a, set()):
        return 0.6
    return 0.0


if __name__ == "__main__":
    g = build_graph()
    print(f"Hindi lexicon: {len(g['hi'])} words with related-term edges")
    print(f"Marathi lexicon: {len(g['mr'])} words with related-term edges")
    sample = list(g["hi"].items())[:5]
    for w, rel in sample:
        print(w, "->", rel)