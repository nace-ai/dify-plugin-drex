<a href="https://nace.ai"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.png">
  <img src="docs/assets/hero-light.png" alt="Drex for Dify, by Nace.AI: let a decision model pick the branch. A support ticket, 'I was charged twice for my order #1234', goes to Drex's Choose tool with the question 'Which team should handle this ticket?'. Drex gives Billing 0.994, Tech support 0.004 and Shipping 0.002, and the workflow takes the Billing branch. The probabilities are from a real call to drex-latest.">
</picture></a>

Drex is Nace's decision model: it answers typed questions with calibrated probabilities. This repository holds two
[Dify](https://github.com/langgenius/dify) plugins that put Drex where a workflow decides where to go next.

| Plugin | What it adds | Use it in |
| --- | --- | --- |
| [`drex-dify-classifier`](drex-dify-classifier) | The model `drex-latest` (Drex Max v2), and `drex-max-v1.2` as a pinned version | A **Question Classifier** node. Category IDs and branches stay as they are. |
| [`drex-dify-tools`](drex-dify-tools) | **Yes / No** and **Choose** tools, with probabilities | Any workflow, chatflow or agent. Branch on the outputs with **IF/ELSE**. |

Dify does not let one plugin hold both a model and tools, so they install separately.

## Benchmark

In Dify's Question Classifier node, on 385 banking77 questions with 77 categories each (11 December 2026):

| Model | Accuracy | Cost per 1,000 questions |
| --- | --- | --- |
| Drex plugin, `drex-max-v1.2` | **84.7%** | **$0.035** |
| TypeSafe's Jev plugin, `jev-1.13.0` | 79.7% | $0.064 |

That is 24% fewer questions sent to the wrong category. [`eval/`](eval) has the method, every answer, and one command to run it again.

## Quick start

1. Sign in at https://console.nace.ai/dashboard and create a key under **API Keys**.
2. Install a plugin from the Dify Marketplace, or upload its `.difypkg` from this repository's releases under
   **Plugins > Install plugin > Local package file**.
3. Paste the key: **Settings > Model Provider > Drex** for the classifier, **Tools > Drex > Authorize** for the tools.

Each plugin's README has the details.

## Development

Each plugin is its own directory with its own `requirements.txt`:

```bash
cd drex-dify-classifier            # or drex-dify-tools
uv venv && uv pip install -r requirements.txt pytest ruff
uv run pytest && uv run ruff check . && uv run ruff format --check .
dify plugin package . -o ../dist/drex-dify-classifier-0.1.1.difypkg
```

`dify` is the [plugin CLI](https://github.com/langgenius/dify-plugin-daemon/releases). Every request names its
plugin in `X-Nace-Client` and `User-Agent`, as `<manifest name>/<manifest version>`; the tests check it.

## Support

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai

X: https://x.com/NaceAI

LinkedIn: https://www.linkedin.com/company/nace-ai/

## License

[MIT](LICENSE)
