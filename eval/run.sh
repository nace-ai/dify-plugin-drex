#!/usr/bin/env bash
# Runs the three configurations and writes results/*.jsonl. Needs Linux: the TypeSafe SDK's
# truststore recurses under the plugin SDK's gevent on macOS. See README.md for the Docker command.
set -euo pipefail
cd "$(dirname "$0")"
JEV_COMMIT=2d3721d1a24c9ec82d2a3bba3d8b58127809506d # langgenius/dify-official-plugins, typesafe_ai 0.0.2
DATA=banking77-test.parquet

[ -f $DATA ] || curl -sSfL -o $DATA \
  "https://huggingface.co/datasets/PolyAI/banking77/resolve/refs%2Fconvert%2Fparquet/default/test/0000.parquet"
echo "1f40f777c33f0edfa6c530ff84fe2878db6490838c12d22d036f626948905341  $DATA" | sha256sum -c -

rm -rf work && mkdir work
git clone -q --filter=blob:none --sparse https://github.com/langgenius/dify-official-plugins work/official
git -C work/official sparse-checkout set models/typesafe_ai
git -C work/official checkout -q $JEV_COMMIT
JEV=$PWD/work/official/models/typesafe_ai
DREX=$PWD/../drex-dify-classifier

# Drex's plugin pointed at TypeSafe's API, at TypeSafe's listed price: the same request, Jev's model.
cp -r "$DREX" work/drex-on-jev
sed -e 's/drex-max-v1.2/jev-latest/' -e 's/"0.04"/"0.042"/' \
  "$DREX/models/llm/drex-max-v1.2.yaml" >work/drex-on-jev/models/llm/jev-latest.yaml

for p in drex jev; do
  python -m venv work/venv-$p
  req=$DREX/requirements.txt && [ $p = jev ] && req=$JEV/requirements.txt
  work/venv-$p/bin/pip -q install -r "$req" pyarrow
  work/venv-$p/bin/pip -q install --no-deps graphon==0.9.0
done

work/venv-drex/bin/python run.py "$DREX" DrexLargeLanguageModel drex-max-v1.2 DREX_API_KEY results/drex-plugin.jsonl
work/venv-jev/bin/python run.py "$JEV" TypeSafeAILargeLanguageModel jev-1.13.0-only-for-question-classifier \
  TYPESAFE_API_KEY results/jev-plugin.jsonl
work/venv-drex/bin/python run.py "$PWD/work/drex-on-jev" DrexLargeLanguageModel jev-latest TYPESAFE_API_KEY \
  results/jev-latest-drex-request.jsonl https://api.typesafe.ai/v1
python summarize.py
