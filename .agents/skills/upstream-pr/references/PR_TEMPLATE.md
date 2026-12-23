# Pull Request — modèle (style amont, anglais)

```markdown
## Summary

<One or two sentences: what this PR adds or fixes.>

## Motivation

<Why this change is needed; link the model/architecture/format/workflow or bug
context. Facts observed (versions, files, logs) — no internal process jargon.>

## Changes

- <bullet per logical change / file group; mention new modules, catalogue
  entries, docs and tests.>

## Testing

- Hardware / OS: <e.g. RTX 5080 Laptop 16 GB, Linux, CUDA 13.2>
- PyTorch / torchvision: <e.g. 2.15.0+cu132 and 2.16.0+cu132>
- Commands: `python -m unittest discover -s spaghui_app/tests`
  and <smoke/check_install if run>.
- Model files tested (name, source, license): <if applicable; no weights attached.>
- Results: <pass/fail counts, GPU memory, notable logs.>

## Compatibility and limitations

<Formats supported / still rejected, GPU requirements (e.g. NVFP4 tensor cores
need Blackwell; fallback dequantization path), known limits, follow-up work.>

## Checklist

- [ ] Only upstream-compatible code, tests and docs are included (no fork-local
      process/config files, no `[PRD/TICKET]` references in commits).
- [ ] Model catalogue updated when a new architecture, quantization or
      checkpoint format is supported (`spaghui_app/model_catalog/*.json`).
- [ ] Tests added/updated (`spaghui_app/tests/`), and `unittest` suite passes.
- [ ] No model weights or secrets included; no unrelated reformatting.
```
