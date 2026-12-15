# Drex for Question Classifier

Drex is Nace's decision model: it answers typed questions with calibrated probabilities. This plugin lets a Dify **Question Classifier** node pick its category with Drex. Category IDs, branches and the rest of the workflow stay as they are.

## Setup

1. Sign in at https://console.nace.ai/dashboard and create a key under **API Keys**.
2. In Dify, install the plugin, open **Settings > Model Provider > Drex** and paste the key.
3. In a Question Classifier node, select the model `drex-latest`. It serves the newest Drex Max (`drex-max-v2` since 14 December 2026). `drex-max-v1.2` stays available for workflows that pin that version.

## How it works

On each run the plugin asks Drex one question: which of the node's categories the query belongs to. The query goes in as the state, with the conversation history when the node's memory is on, and the node's instructions go with the question. The node branches on the category Drex gives the highest probability. A node with a single category needs no call.

## Limits

- Question Classifier nodes only. Any other node gets an error, because the model does not generate text.
- Text only. Images from the node's vision setting are not sent.

## Connection

The plugin connects only to `https://console.nace.ai`, over HTTPS, with a 30-second timeout.

## Pricing

$0.04 per million input tokens; output tokens are free. Dify shows the cost of each run.

## Benchmark

In Dify's Question Classifier node, on 385 banking77 questions with 77 categories each, Drex (`drex-max-v1.2`) picks the right category for 84.7%, against 79.7% for TypeSafe's Jev plugin, at about half the cost per question (11 December 2026). The [eval](https://github.com/nace-ai/dify-plugin-drex/tree/main/eval) has the method, every answer, and the command to run it again.

On the [Artificial Analysis Decision Index](https://artificialanalysis.ai/evaluations/artificial-analysis-decision-index) v2.1, Drex Max v1.1 scores 72.6 and Jev 1.14 scores 66.2 (11 December 2026).

## Support

Source: https://github.com/nace-ai/dify-plugin-drex

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai
