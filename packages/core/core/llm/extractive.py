"""Offline answer provider that quotes source passages rather than inventing text."""
import re

from core.llm.base import LLM

_STOP = set("a an the of to in on for is are be do does did what how when where who can i my our we and or about".split())


def terms(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower())) - _STOP


class ExtractiveLLM(LLM):
    model_name = "extractive-local"

    def complete(self, system: str, user: str, max_tokens: int = 512) -> str:
        raise RuntimeError("Extractive provider requires structured sources")

    def answer(self, question: str, sources: list[tuple[int, str, str]], max_tokens: int) -> str:
        query = terms(question)
        best = None
        for number, title, text in sources:
            for line in text.splitlines():
                line = re.sub(r"^#+\s*", "", line.strip())
                if not line or line == title:
                    continue
                overlap = len(query & terms(line))
                if overlap and (best is None or overlap > best[0]):
                    best = (overlap, number, line)
        if best is None:
            return "I could not find this in the documents you have access to."
        _, number, line = best
        # Explicit excerpt: no claim to have synthesized a semantic answer.
        excerpt = " ".join(line.split()[:max(1, max_tokens - 10)])
        # Prevent citation-shaped source content being interpreted as a generated reference.
        excerpt = re.sub(r"\[(\d+)\]", r"(\1)", excerpt)
        return f'Relevant document excerpt: “{excerpt}” [{number}]'
