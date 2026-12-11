"""Print the results table from results/*.jsonl, comparing each run with the Drex plugin's."""

import json
from math import comb
from pathlib import Path

RUNS = {
    "drex-plugin": "Drex plugin, `drex-max-v1.2`",
    "jev-plugin": "TypeSafe plugin, `jev-1.13.0`",
    "jev-latest-drex-request": "`jev-latest`, sent the Drex plugin's request",
}
results = Path(__file__).with_name("results")
rows = {k: [json.loads(line) for line in (results / f"{k}.jsonl").open()] for k in RUNS}
right = {k: [r["got"] == r["gold"] for r in v] for k, v in rows.items()}


def mcnemar(a, b):
    """Exact two-sided McNemar p-value over the questions exactly one run got right."""
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    n, k = only_a + only_b, min(only_a, only_b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n), only_a, only_b


print(
    "| Run | Correct | Accuracy | Cost per 1,000 questions | Drex right, this wrong | This right, Drex wrong | McNemar p |"
)
print("| --- | --- | --- | --- | --- | --- | --- |")
for key, label in RUNS.items():
    n, ok = len(rows[key]), sum(right[key])
    cost = sum(r["price"] for r in rows[key]) / n * 1000
    cells = ["", "", ""]
    if key != "drex-plugin":
        p, drex_only, this_only = mcnemar(right["drex-plugin"], right[key])
        cells = [str(drex_only), str(this_only), f"{p:.3f}"]
    print(f"| {label} | {ok}/{n} | {ok / n:.1%} | ${cost:.3f} | " + " | ".join(cells) + " |")
