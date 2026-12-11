# Drex

Drex is Nace's decision model: it answers typed questions with calibrated probabilities. This plugin adds two Drex tools to Dify workflows, chatflows and agents. Branch on their outputs with an IF/ELSE node.

| Tool | Inputs | Outputs |
| --- | --- | --- |
| **Yes / No** | `state`, `question` | `answer` (`yes` or `no`), `probability` of yes |
| **Choose** | `state`, `question`, `options` (one per line) | `choice` (as written in options), `confidence`, `probabilities` per option |

## Setup

1. Sign in at https://console.nace.ai/dashboard and create a key under **API Keys**.
2. In Dify, install the plugin, open **Tools > Drex > Authorize** and paste the key.

## Example: route a support ticket

User Input > **Choose** > IF/ELSE > one branch per team.

- `state`: the ticket text
- `question`: `Which team should handle this ticket?`
- `options`: `Billing`, `Shipping` and `Tech support`, one per line

In IF/ELSE, compare `choice` with each option. To send unsure tickets to a person, add a branch on `confidence`, for example below 0.7.

**Yes / No** works the same way: branch on `answer is yes`, or on `probability` with your own threshold.

## Limits

The tools see only what you pass in `state`. They do not add the conversation history; put it in `state` when it matters.

## Connection

The plugin connects only to `https://console.nace.ai`, over HTTPS, with a 30-second timeout. It uses the `drex-latest` model.

## Pricing

$0.04 per million input tokens; output tokens are free.

## Benchmark

On the [Artificial Analysis Decision Index](https://artificialanalysis.ai/evaluations/artificial-analysis-decision-index) v2.1, Drex Max v1.1 scores 72.6 and Jev 1.14 scores 66.2 (11 December 2026).

## Support

Source: https://github.com/nace-ai/dify-plugin-drex

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai
