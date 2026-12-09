"""Замер времени работы анализа"""

import sys
import time
from pathlib import Path

from character_graph.analyzer import analyze, parse_characters
from character_graph.graph import draw_graph
from character_graph.text_processing import lemma

EXAMPLES = Path(__file__).resolve().parent / "src/character_graph/examples"


def load_text() -> str:
    """Читает текст из первого аргумента или повторяет сказку-пример."""
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).read_text(encoding="utf-8")
    return (EXAMPLES / "tale.txt").read_text(encoding="utf-8") * 1000


def load_characters() -> dict[str, list[str]]:
    """Читает персонажей из второго аргумента или берёт примеры."""
    if len(sys.argv) > 2:
        path = Path(sys.argv[2])
    else:
        path = EXAMPLES / "characters.txt"
    return parse_characters(path.read_text(encoding="utf-8"))


def main() -> None:
    """Замеряет время анализа на частях текста: 1/8, 1/4, 1/2 и целом."""
    characters = load_characters()
    full_text = load_text()

    print(f"{'слов':>9} {'анализ, с':>10} {'рост':>6}")
    previous = None
    for part in (8, 4, 2, 1):
        text = full_text[: len(full_text) // part]
        lemma.cache_clear()
        start = time.perf_counter()
        result = analyze(text, characters)
        elapsed = time.perf_counter() - start
        growth = f"x{elapsed / previous:.1f}" if previous else ""
        print(f"{len(text.split()):>9} {elapsed:>10.2f} {growth:>6}")
        previous = elapsed

    start = time.perf_counter()
    draw_graph(result)
    elapsed = time.perf_counter() - start
    print(
        f"Отрисовка графа ({len(result.mentions)} вершин, "
        f"{len(result.links)} рёбер): {elapsed:.2f} с"
    )


if __name__ == "__main__":
    main()
