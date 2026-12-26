"""Measure retrieval quality instead of guessing the threshold.

Fill evaluation/questions.json with questions whose answer you know is
in your documents/memories, then run from the project root:

    python -m evaluation.run_eval

Each item: {"question": "...", "expected_contains": "text that must
appear in a retrieved chunk"}. Reports recall@5 and the rank of the
first hit, so chunk size / PAIOS_RELEVANCE_THRESHOLD changes can be
compared with numbers.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.search_service import search_documents  # noqa: E402

QUESTIONS_FILE = Path(__file__).with_name("questions.json")
TOP_K = 5


def main():
    items = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    items = [i for i in items if not i.get("sample")]
    if not items:
        print(
            "No real questions yet. Copy the samples in "
            "evaluation/questions.json, remove \"sample\": true, and "
            "write questions about your own documents."
        )
        return
    hits, ranks = 0, []
    for item in items:
        results = search_documents(item["question"], results_count=TOP_K)
        rank = next(
            (
                index + 1
                for index, result in enumerate(results)
                if item["expected_contains"].lower()
                in result["document"].lower()
            ),
            None,
        )
        if rank:
            hits += 1
            ranks.append(rank)
        print(f"{'HIT ' if rank else 'MISS'} rank={rank}  {item['question']}")
    print(
        f"\nRecall@{TOP_K}: {hits}/{len(items)} = {hits / len(items):.0%}"
        + (f", mean hit rank {sum(ranks) / len(ranks):.1f}" if ranks else "")
    )


if __name__ == "__main__":
    main()
