import re


def _parts(text: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return [part for part in re.split(r"[^A-Za-z0-9]+", spaced) if part]


def to_snake(text: str) -> str:
    return "_".join(part.lower() for part in _parts(text))


def to_camel(text: str) -> str:
    parts = [part.lower() for part in _parts(text)]
    if not parts:
        return ""
    return parts[0] + "".join(part.capitalize() for part in parts[1:])
