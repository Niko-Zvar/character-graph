"""Замер времени работы анализа"""

import sys
import time
from pathlib import Path
from statistics import median, quantiles

from character_graph.analyzer import Graph, analyze, parse_characters
from character_graph.graph import draw_graph

EXAMPLES = Path(__file__).resolve().parent / "src/character_graph/examples"
BATCH_SIZES = (10, 100, 1000)
REPEATS = 20


def load_text() -> str:
    """Читает текст из первого аргумента или повторяет сказку-пример."""
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).read_text(encoding="utf-8")
    return (EXAMPLES / "tale.txt").read_text(encoding="utf-8")


def load_characters() -> dict[str, list[str]]:
    """Читает персонажей из второго аргумента или берёт примеры."""
    if len(sys.argv) > 2:
        path = Path(sys.argv[2])
    else:
        path = EXAMPLES / "characters.txt"
    return parse_characters(path.read_text(encoding="utf-8"))


def run_batch(
    texts: list[str], characters: dict[str, list[str]]
) -> list[Graph]:
    """Анализирует пакет текстов."""
    return [analyze(text, characters) for text in texts]


def main() -> None:
    """Замеряет время пакетов запросов и время отрисовки графа."""
    characters = load_characters()
    full_text = load_text()

    header = ("запросов", "p50, мс", "p95, мс", "min, мс", "max, мс")
    print(" ".join(f"{name:>9}" for name in header))
    for size in BATCH_SIZES:
        texts = [full_text] * size
        run_batch(texts, characters)  # прогрев вне замера

        samples_ms = []
        for _ in range(REPEATS):
            start = time.perf_counter()
            run_batch(texts, characters)
            samples_ms.append((time.perf_counter() - start) * 1000)

        p50 = median(samples_ms)
        p95 = quantiles(samples_ms, n=100, method="inclusive")[94]
        print(
            f"{size:>9} {p50:>9.1f} {p95:>9.1f} "
            f"{min(samples_ms):>9.1f} {max(samples_ms):>9.1f}"
        )

    result = analyze(full_text, characters)
    start = time.perf_counter()
    draw_graph(result)
    elapsed = time.perf_counter() - start
    print(
        f"Отрисовка графа ({len(result.mentions)} вершин, "
        f"{len(result.links)} рёбер): {elapsed:.2f} с"
    )


if __name__ == "__main__":
    main()
