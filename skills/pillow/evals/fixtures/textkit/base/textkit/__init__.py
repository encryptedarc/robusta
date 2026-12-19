def word_count(text: str) -> int:
    return len(text.split())


def title_case(text: str) -> str:
    return " ".join(w.capitalize() for w in text.split())
