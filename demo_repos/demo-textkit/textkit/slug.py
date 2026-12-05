import re
import unicodedata


def slugify(text: str) -> str:
    """Lowercase ASCII slug with single hyphens and no leading or trailing hyphen."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")
