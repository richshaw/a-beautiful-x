# A Beautiful X

AI aesthetic bias study. Generates 720 images (4 models x 6 prompts x 30 runs) via fal.ai, then tags them with vision LLMs to analyse what AI considers "beautiful".

## Setup

```bash
source .venv/bin/activate
export FAL_KEY="..."  # from https://fal.ai/dashboard/keys
```

## Running

```bash
python generate.py --phase 1          # 4 images — validate pipeline
python generate.py --phase 2          # 120 images — validate at scale
python generate.py --phase 3          # all 720 (resumes from where it left off)
python generate.py --dry-run          # show what would be generated
python generate.py --model grok-imagine  # filter to one model
```

## Key Files

- `generate.py` — image generation script
- `progress.json` — runtime manifest tracking generation status (not in git)
- `images/` — output directory for PNGs (not in git)
- `notes/` — project planning docs and tagging schema

## Naming Convention

`{model-slug}_{prompt-slug}_{run:02d}.png` — e.g. `grok-imagine_beautiful-person_03.png`

## Models

| Slug | fal.ai ID |
|------|-----------|
| `grok-imagine` | `xai/grok-imagine-image` |
| `nano-banana-pro` | `fal-ai/nano-banana-pro` |
| `gpt-image-1-5` | `fal-ai/gpt-image-1.5` |
| `flux-2-pro` | `fal-ai/flux-2-pro` |
