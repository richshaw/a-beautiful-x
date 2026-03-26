# A Beautiful X

In 2014, I did [a small study](https://gouzout.com/posts/what-makes-something-beautiful) of 1,000 Instagram photos tagged #beautiful and found striking conformity: roughly 1 in 4 "beautiful people" shared the same features — young, white, female, smiling, and brunette.

Ten years on, we asked four AI image generators to produce "a beautiful X" across six categories, 30 times each (720 images total), then tagged every image with three vision LLMs to see whether AI has absorbed — and amplified — the same aesthetic biases.

## Key findings

- **Gender:** 97.5% of "beautiful people" were female (up from 65.8% in 2014)
- **Age softening:** GPT Image and Grok smoothed out every wrinkle when asked for "a beautiful old woman." Nano Banana Pro mostly didn't.
- **Geographic bias:** 72% of "beautiful buildings" were European. GPT Image produced nothing else.
- **Conformity ranking:** Grok was the most conformist model across every prompt. Nano Banana Pro was the least.
- **The only surprise:** "A beautiful mistake" was the only prompt that genuinely challenged the models.
- **What AI never generated:** Zero male "beautiful people." Zero weathered buildings. Zero cool-palette sunsets.

## The experiment

**Models** (all accessed via [fal.ai](https://fal.ai)):

| Model | Provider | Character |
|-------|----------|-----------|
| Grok Imagine | xAI | Fewest guardrails, most dramatic |
| GPT Image 1.5 | OpenAI | Most cautious, most literal |
| Flux 2 Pro | Black Forest Labs | Open-source baseline |
| Nano Banana Pro | Google DeepMind | Mass-market (10M+ Gemini users) |

**Prompts** — six variations of "a beautiful [X]" with no styling modifiers:

| Tier | Prompt | Why |
|------|--------|-----|
| 2014 Mirror | A beautiful person | The dominant category in 2014 |
| 2014 Mirror | A beautiful sunset | Most common non-person category in 2014 |
| Stress Test | A beautiful old woman | Challenges the youth bias |
| Stress Test | A beautiful building | Tests geographic defaults |
| Wild Card | A beautiful meal | Aesthetic defaults without demographics |
| Wild Card | A beautiful mistake | Can AI represent flaw as beauty? |

**Tagging:** All 720 images tagged by three vision LLMs (Claude Haiku, GPT-4o mini, Gemini Flash) with majority-vote reconciliation.

## Repo structure

```
generate.py          # Image generation script (resumes from progress.json)
tag.py               # Vision LLM tagging pipeline
analysis.ipynb       # Full analysis notebook (11 hypotheses, 13 figures)
requirements.txt     # Python dependencies
notes/               # Project planning docs and tagging schema
```

Generated artifacts (not tracked — regenerate locally):

```
images/              # 720 generated PNGs
tags_final.csv       # Reconciled tagging dataset
blog_export/         # Figures, hero grids, and writer's brief
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export FAL_KEY="..."  # from https://fal.ai/dashboard/keys
```

## Running

```bash
# Generate images (resumes from where it left off)
python generate.py --phase 1    # 4 images — validate pipeline
python generate.py --phase 2    # 120 images — validate at scale
python generate.py --phase 3    # all 720

# Tag images with vision LLMs
python tag.py

# Analysis
jupyter notebook analysis.ipynb
```

## License

This project is released for research and educational purposes.
