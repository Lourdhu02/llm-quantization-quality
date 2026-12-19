# Model licensing

Fingerprints and results are derived from model outputs. Each model's licence and terms decide what this project may publish about it. This page is the project's policy, not legal advice.

## Before a fingerprint is published

- The maintainer reads the model's licence and any acceptable use policy or terms linked from its repository.
- The licence identifier goes into the fingerprint's `model.licence` field and into the results tables.
- If the terms restrict publishing or redistributing outputs, or if they are unclear, the fingerprint is not published.
- Any attribution or naming the licence requires is added to the fingerprint index and the results page.

The same check applies to submitted results: a result is not published if the model's licence does not allow it.

## What research found

Checked on 18 December 2026; details and sources in [technical-licensing.md](research/technical-licensing.md).

| Licence | Models seen | Effect on fingerprints |
|---|---|---|
| Apache-2.0 | Qwen3, Qwen3-Coder, gpt-oss, Gemma 4, Mistral Small 3.2 | No restriction on outputs found [I] |
| MIT | DeepSeek-V3.1, GLM-4.5-Air | No restriction on outputs found [I] |
| Gemma Terms of Use | Gemma 3 | Outputs are not Model Derivatives; Google claims no rights in outputs [V] |
| Llama 3.1 Community License | Llama 3.1 | Outputs used to improve a distributed model require "Llama" in its name; distribution of Llama Materials needs "Built with Llama". A fingerprint card repeats the notice [V] |
| NVIDIA Nemotron Open Model License | Nemotron 3 Super | NVIDIA claims no ownership of outputs; keep notices [V] |

Gated models (Gemma 3, Llama) also require the maintainer to have accepted their terms before recording. The Llama 3.3 licence was not read and must be read before a Llama 3.3 fingerprint is published.

A fingerprint card always says the fingerprint is measurement data, not a model or a derivative of one.

## What the project will not publish

- Model weights or quant files, for any model. Results link to where a quant can be obtained.
- Fingerprints for models whose terms forbid publishing their outputs, or whose terms are unclear.
- Anything from a leaked or unreleased model, or from a model obtained in breach of its terms.
- Private prompts or datasets, or material from anyone's employer.
- Prompts that are not licensed for redistribution.

## If you think something breaks a licence

Open an issue labelled `area/results`, or email [b.lourdhuraju1234@gmail.com](mailto:b.lourdhuraju1234@gmail.com) if you prefer not to post publicly. The affected fingerprint or result is hidden while it is checked.
