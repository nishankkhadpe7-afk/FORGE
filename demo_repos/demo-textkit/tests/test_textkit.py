import pytest

from textkit.cases import to_camel, to_snake
from textkit.slug import slugify
from textkit.stats import average_word_length, char_frequency, top_words, word_count
from textkit.tokenize import sentences, words
from textkit.wrap import wrap


@pytest.mark.parametrize("text, expected", [
    ("Hello, World!", ["hello", "world"]),
    ("don't stop", ["don't", "stop"]),
    ("  ", []),
    ("a1 b2-c3", ["a1", "b2", "c3"]),
])
def test_words(text, expected):
    assert words(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("One. Two! Three?", ["One.", "Two!", "Three?"]),
    ("No terminator", ["No terminator"]),
    ("", []),
    ("  Spaces.   Around.  ", ["Spaces.", "Around."]),
])
def test_sentences(text, expected):
    assert sentences(text) == expected


def test_word_count():
    assert word_count("the quick brown fox") == 4
    assert word_count("") == 0


def test_char_frequency_ignores_case_and_non_letters():
    assert char_frequency("Aa1 b!") == {"a": 2, "b": 1}


def test_top_words_orders_by_count_then_alphabet():
    text = "b a b a c"
    assert top_words(text, 2) == [("a", 2), ("b", 2)]
    assert top_words(text, 10)[-1] == ("c", 1)


def test_top_words_zero_and_negative():
    assert top_words("a b", 0) == []
    with pytest.raises(ValueError):
        top_words("a b", -1)


def test_average_word_length():
    assert average_word_length("aa bbbb") == 3.0
    assert average_word_length("") == 0.0


@pytest.mark.parametrize("text, expected", [
    ("Hello, World!", "hello-world"),
    ("  Crème Brûlée  ", "creme-brulee"),
    ("---a---b---", "a-b"),
    ("", ""),
])
def test_slugify(text, expected):
    assert slugify(text) == expected


@pytest.mark.parametrize("text, width, expected", [
    ("the quick brown fox", 10, ["the quick", "brown fox"]),
    ("a b c", 1, ["a", "b", "c"]),
    ("supercalifragilistic word", 5, ["supercalifragilistic", "word"]),
    ("", 10, []),
    ("exact fit", 9, ["exact fit"]),
])
def test_wrap(text, width, expected):
    assert wrap(text, width) == expected


def test_wrap_rejects_bad_width():
    with pytest.raises(ValueError):
        wrap("x", 0)


@pytest.mark.parametrize("text, expected", [
    ("helloWorld", "hello_world"),
    ("Hello World-again", "hello_world_again"),
    ("already_snake", "already_snake"),
    ("", ""),
])
def test_to_snake(text, expected):
    assert to_snake(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("hello_world", "helloWorld"),
    ("Hello World again", "helloWorldAgain"),
    ("single", "single"),
    ("", ""),
])
def test_to_camel(text, expected):
    assert to_camel(text) == expected
