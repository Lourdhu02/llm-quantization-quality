# Model licences and published logprob data

Checked on 18 December 2026. This is research, not legal advice. The policy is in [MODEL-LICENSING.md](../MODEL-LICENSING.md).

A fingerprint holds a model's outputs (log probabilities) on the project's own prompts. It holds no weights. [I]

## Licences of likely reference models

Licence tags read from the Hugging Face model API.

| Model | Licence tag | Gated | Source |
|---|---|---|---|
| Qwen/Qwen3-32B | apache-2.0 | No | [V] https://huggingface.co/Qwen/Qwen3-32B |
| Qwen/Qwen3-235B-A22B | apache-2.0 | No | [V] https://huggingface.co/Qwen/Qwen3-235B-A22B |
| Qwen/Qwen3-Coder-30B-A3B-Instruct | apache-2.0 | No | [V] https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct |
| openai/gpt-oss-120b and gpt-oss-20b | apache-2.0 | No | [V] https://huggingface.co/openai/gpt-oss-120b |
| google/gemma-4-31B-it | apache-2.0 | No | [V] https://huggingface.co/google/gemma-4-31B-it |
| google/gemma-3-27b-it | gemma | Yes, manual | [V] https://huggingface.co/google/gemma-3-27b-it |
| mistralai/Mistral-Small-3.2-24B-Instruct-2506 | apache-2.0 | No | [V] https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506 |
| deepseek-ai/DeepSeek-V3.1 | mit | No | [V] https://huggingface.co/deepseek-ai/DeepSeek-V3.1 |
| zai-org/GLM-4.5-Air | mit | No | [V] https://huggingface.co/zai-org/GLM-4.5-Air |
| meta-llama/Llama-3.3-70B-Instruct | llama3.3 | Yes, manual | [V] https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct |
| nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16 | NVIDIA Nemotron Open Model License | No | [V] https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16 |

## Terms that touch outputs

- **Gemma Terms of Use** (last modified 1 April 2026): "Outputs are not deemed Model Derivatives", and Google "claims no rights in Outputs". Gemma 4 is under a separate licence page linked as Apache. [V] https://gemma.ai/resources/terms/
- **Llama 3.1 Community License**: distributing Llama Materials needs a copy of the agreement and a "Built with Llama" notice. Using outputs to create or improve an AI model that is distributed requires "Llama" at the start of that model's name. [V] https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE The Llama 3.3 licence was not read; it must be read before a Llama 3.3 fingerprint is published.
- **NVIDIA Nemotron Open Model License** (v. 15 December 2025): NVIDIA does not claim ownership of outputs; redistribution of derivative works keeps notices. [V] https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-nemotron-open-model-license/
- Apache-2.0 and MIT place no restriction on outputs. [I]

## Reading for this project

1. Publishing logprobs from Apache-2.0 and MIT models raises no licence question found. [I]
2. Gemma 3 outputs are not derivatives under the Gemma terms, so a fingerprint is not a Model Derivative; the Prohibited Use Policy still applies to how Gemma is used. [I]
3. Llama outputs may be published; the naming rule applies only if someone trains a model on them. A fingerprint is not suitable training data at top-k scale, but the fingerprint card should repeat the Llama notice. [I] Gated models also require the maintainer to have accepted the licence before recording. [I]
4. A fingerprint must not be described as a model or a derivative work. The card says it is measurement data. [I]
5. Prompt licences are a separate question; see the [prompt-set spec](../specs/prompt-set-spec.md).

quantgap applies the same rule: put the model's licence in the pack and do not publish for models whose licence forbids sharing outputs. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/packs.md
