from collections import Counter

from .tokenize import words


def word_count(text: str) -> int:
    return len(words(text))


def char_frequency(text: str) -> dict[str, int]:
    """Count letters only, case-insensitively."""
    return dict(Counter(char.lower() for char in text if char.isalpha()))


def top_words(text: str, n: int = 3) -> list[tuple[str, int]]:
    """Most common words; ties break alphabetically."""
    if n < 0:
        raise ValueError("n must be nonnegative")
    counts = Counter(words(text))
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:n]


def average_word_length(text: str) -> float:
    found = words(text)
    if not found:
        return 0.0
    return sum(len(word) for word in found) / len(found)
