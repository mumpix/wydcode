# Example: Ornith HumanEval with Socra Harness

```bash
socra-harness eval humaneval \
  --name ornith \
  --model <models>/ornith-1.0-35b-Q6_K.gguf \
  --llama-cli <workspace>/axiom-llama-cpp/build-desktop/bin/llama-cli \
  --tasks <workspace>/mumpixDB/benchmarks/frontier-coding/fixtures/humaneval-openai-full-164.jsonl \
  --mode socra \
  --gpu-layers 999 \
  --no-cpu-fallback
```

Known local result from the corrected harness:

- `145/164`
- pass@1 `0.8841`
- GPU generations `164/164`
- CPU fallback `0/164`

Open the terminal UI in another shell:

```bash
socra-harness tui --state-dir .socra
```
