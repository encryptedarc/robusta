import sys
from textkit import word_count, title_case


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: textkit <count|title> TEXT")
        return 2
    cmd, *rest = argv
    text = " ".join(rest)
    if cmd == "count":
        print(word_count(text))
        return 0
    if cmd == "title":
        print(title_case(text))
        return 0
    print(f"unknown command: {cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
