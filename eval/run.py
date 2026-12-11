"""Run one Question Classifier plugin over the banking77 sample, with the prompt Dify sends.

usage: python run.py <plugin_dir> <model_class> <model> <api_key_env> <out.jsonl> [base_url]
"""

import importlib
import importlib.util
import json
import os
import sys
from collections import defaultdict
from importlib.metadata import distribution
from pathlib import Path

import pyarrow.parquet as pq
import yaml
from dify_plugin.entities.model import AIModelEntity
from dify_plugin.entities.model.message import (
    AssistantPromptMessage,
    SystemPromptMessage,
    UserPromptMessage,
)

plugin_dir, cls_name, model_name, key_env, out = sys.argv[1:6]
base_url = sys.argv[6] if len(sys.argv) > 6 else None
data = Path(__file__).with_name("banking77-test.parquet").resolve()
out = Path(out).resolve()
sys.path.insert(0, plugin_dir)
os.chdir(plugin_dir)
llm = importlib.import_module("models.llm.llm")
if base_url:
    llm.BASE_URL = base_url

# Dify's own Question Classifier prompts, from the graphon release Dify 1.21 runs.
spec = importlib.util.spec_from_file_location(
    "templates",
    distribution("graphon").locate_file("graphon/nodes/question_classifier/template_prompts.py"),
)
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)

labels = json.loads(pq.read_schema(data).metadata[b"huggingface"])["info"]["features"]["label"]
categories = [
    {"category_id": str(i + 1), "category_name": n.replace("_", " ")}
    for i, n in enumerate(labels["names"])
]
# The first five test questions of each of the 77 labels, in file order.
per_label = defaultdict(list)
for row in pq.read_table(data).to_pylist():
    if len(per_label[row["label"]]) < 5:
        per_label[row["label"]].append(row)
sample = [r for label in sorted(per_label) for r in per_label[label]]


def messages(query):
    return [
        SystemPromptMessage(content=T.QUESTION_CLASSIFIER_SYSTEM_PROMPT.format(histories="")),
        UserPromptMessage(content=T.QUESTION_CLASSIFIER_USER_PROMPT_1),
        AssistantPromptMessage(content=T.QUESTION_CLASSIFIER_ASSISTANT_PROMPT_1),
        UserPromptMessage(content=T.QUESTION_CLASSIFIER_USER_PROMPT_2),
        AssistantPromptMessage(content=T.QUESTION_CLASSIFIER_ASSISTANT_PROMPT_2),
        UserPromptMessage(
            content=T.QUESTION_CLASSIFIER_USER_PROMPT_3.format(
                input_text=query,
                categories=json.dumps(categories, ensure_ascii=False),
                classification_instructions="",
            )
        ),
    ]


schema = yaml.safe_load(Path(f"models/llm/{model_name}.yaml").read_text())
model = getattr(llm, cls_name)([AIModelEntity.model_validate(schema)])
creds = {"api_key": os.environ[key_env]}


def one(row):
    try:
        chunks = list(model.invoke(model_name, creds, messages(row["text"]), {}, stream=True))
        got = json.loads("".join(c.delta.message.content for c in chunks))["category_id"]
        usage = next(c.delta.usage for c in reversed(chunks) if c.delta.usage)
        tokens, price, error = usage.prompt_tokens, float(usage.total_price), None
    except Exception as e:  # noqa: BLE001  # a failed call counts as a wrong answer
        got, tokens, price, error = None, 0, 0.0, f"{type(e).__name__}: {e}"[:300]
    gold = str(row["label"] + 1)
    return {
        "text": row["text"],
        "gold": gold,
        "got": got,
        "input_tokens": tokens,
        "price": price,
        "error": error,
    }


# One call at a time: the SDK's model object is not thread-safe.
rows = [one(r) for r in sample]
out.write_text("".join(json.dumps(r) + "\n" for r in rows))
print(
    out.name,
    f"{sum(r['got'] == r['gold'] for r in rows)}/{len(rows)}",
    f"errors={sum(bool(r['error']) for r in rows)}",
)
