import re

_WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def words(text: str) -> list[str]:
    """Lowercased words; apostrophes inside a word are kept ("don't")."""
    return [match.group(0).lower() for match in _WORD.finditer(text)]


def sentences(text: str) -> list[str]:
    """Split on ., ! or ? followed by whitespace; blank input yields an empty list."""
    stripped = text.strip()
    if not stripped:
        return []
    return [part.strip() for part in _SENTENCE_END.split(stripped) if part.strip()]
