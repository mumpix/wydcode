# Example: Ornith HumanEval with wydcode

```bash
MODEL_PATH="$HOME/models/ornith-1.0-35b-Q6_K.gguf"
LLAMA_CLI="$HOME/src/llama.cpp/build/bin/llama-cli"
TASKS_PATH="$HOME/benchmarks/humaneval-openai-full-164.jsonl"

wydcode eval humaneval \
  --name ornith \
  --model "$MODEL_PATH" \
  --llama-cli "$LLAMA_CLI" \
  --tasks "$TASKS_PATH" \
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
wydcode tui --state-dir .socra
```
