import re


def norm_text(s: str) -> str:
    """Lower-case, drop apostrophes and naively singularise ('ohm's' / 'ohms' -> 'ohm') so retrieval is forgiving."""
    s = re.sub(r"[’']s?\b", "", s.lower())
    return re.sub(r"\b(\w{3,}?)s\b", r"\1", s)
