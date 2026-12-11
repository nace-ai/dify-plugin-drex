# Question Classifier eval: banking77

Drex and Jev in Dify's Question Classifier node, on the same questions, with the prompt Dify sends.

- **Questions:** the [banking77](https://huggingface.co/datasets/PolyAI/banking77) test split (PolyAI, CC BY 4.0): the first five questions of each of its 77 categories, 385 in all. Every question offers all 77 categories.
- **Prompt:** Dify's own Question Classifier messages, from graphon 0.9.0, the release Dify 1.21 runs.
- **Plugins:** each plugin's own code, calling its own API, as the node would: this repository's `drex-dify-classifier` and TypeSafe's `typesafe_ai` 0.0.2 from `langgenius/dify-official-plugins`.
- **Cost:** the input tokens each API reports, at each plugin's listed price ($0.04 per million for Drex, $0.042 for TypeSafe). Output tokens are free on both.

## Results (11 December 2026)

| Run | Correct | Accuracy | Cost per 1,000 questions | Drex right, this wrong | This right, Drex wrong | McNemar p |
| --- | --- | --- | --- | --- | --- | --- |
| Drex plugin, `drex-max-v1.2` | 326/385 | 84.7% | $0.035 |  |  |  |
| TypeSafe plugin, `jev-1.13.0` | 307/385 | 79.7% | $0.064 | 37 | 18 | 0.014 |
| `jev-latest`, sent the Drex plugin's request | 308/385 | 80.0% | $0.063 | 36 | 18 | 0.020 |

Drex sends 59 questions to the wrong category, against 78 for the TypeSafe plugin: 24% fewer. The last row sends the Drex plugin's exact request to TypeSafe's newest model, so the gap is the model's, not the request's. No call failed in any run. `results/` holds every answer.

## Run it

Needs Docker, a Nace key and a TypeSafe key. From the repository root:

```bash
docker run --rm -e DREX_API_KEY -e TYPESAFE_API_KEY -v "$PWD:/repo" -w /repo python:3.12 eval/run.sh
```

`run.sh` downloads banking77 and checks its hash, fetches the TypeSafe plugin at a pinned commit, runs the three configurations one question at a time with `run.py`, and prints the table with `summarize.py`. It runs in Linux because TypeSafe's SDK fails under the plugin SDK on macOS.
