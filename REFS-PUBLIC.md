# REFS-PUBLIC.md - Public References

> Record external public repositories, datasets, documentation, APIs, or other
> public resources that this repository utilizes or depends on.
> This file is tracked and intentionally kept free of private or local-only details.

## Public Repositories

- https://github.com/ollama/ollama - upstream local LLM runtime used by the service layer
- https://github.com/ggml-org/llama.cpp - alternate local model server and
  benchmark backend selected by the serving policy
- https://github.com/openai/codex - optional CLI-backed provider launched by
  the provider fallback chain

## Public Datasets and APIs

- https://ollama.com/ - local inference runtime and model distribution surface used by this repo
- https://api.anthropic.com/ - Anthropic Messages API used by the optional
  cloud provider
- https://api.openai.com/ - OpenAI API used by the optional cloud provider
- https://huggingface.co/ - source for governed GGUF model downloads
- https://api.typesafe.ai/v1/systemone - Jev decision endpoint used by the
  optional task-benchmark runner

## Documentation and Specifications

- https://podman.io/ - container runtime reference for local service deployment
- https://podman.io/getting-started/installation - Podman installation guidance
- https://docs.anthropic.com/en/api/messages - Anthropic Messages API reference
- https://platform.openai.com/docs/api-reference - OpenAI API reference
- https://docs.k3s.io/ - K3s deployment reference used by the optional cluster setup
- https://docs.cilium.io/ - Cilium and Hubble networking/observability reference

## Notes

- crew-chief is local-first and does not require a cloud inference API by
  default; cloud and CLI providers are optional fallbacks.
