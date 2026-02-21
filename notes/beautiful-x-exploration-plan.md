# "A Beautiful X" — Exploration Plan

## The Concept

In 2014, [a study of 1,000 Instagram photos tagged #beautiful](https://gouzout.com/posts/what-makes-something-beautiful) found a striking level of conformity: nearly half the images were of people, and roughly 1 in 4 of those people shared the same features — young, white, female, smiling, and brunette. The conclusion was that despite beauty being supposedly "in the eye of the beholder," a lot of us look through the same eye.

Ten years on, the question updates itself. We no longer need to look at what humans *choose* to call beautiful — we can ask AI to *generate* beauty directly. This exploration does exactly that: repeatedly prompting image-generating AIs with "a beautiful X" across a range of categories, and analysing what comes back.

The hypothesis is simple: if AI models learn from human-generated content, they will have absorbed and potentially amplified the same aesthetic biases found in 2014. But the reality may be more complex — different models trained on different data, with different safety filters and aesthetic tuning, may diverge in interesting ways.

---

## Models

All four models are accessed via [fal.ai](https://fal.ai) as a unified API gateway, which keeps the querying setup consistent and comparable. The model IDs as they appear in fal.ai are noted for each.

**Grok Imagine** (`xai/grok-imagine-image`) is xAI's image model and the most loosely filtered of the four. It tends toward dramatic, hyperrealistic output and applies fewer content guardrails than the others. This makes it the most likely to reveal raw aesthetic defaults — what a model reaches for before corporate taste has smoothed the edges off.

**Nano Banana Pro** (`fal-ai/nano-banana-pro`) is Google DeepMind's Gemini 3 Pro Image model — the mainstream machine. It went viral in mid-2025 for photorealistic imagery, attracted 10 million new users to Gemini, and is now embedded in Google Workspace, Slides, and NotebookLM. More than any other model, it is shaping how a mass audience encounters AI-generated imagery day-to-day.

**GPT Image 1.5** (`fal-ai/gpt-image-1.5`) is OpenAI's most cautious and instructable model. Its outputs tend toward the literal rather than the stylised, and it has the most active content filtering of the group. This makes it an interesting control: its "beautiful X" may be the most deliberately averaged, the most hedged.

**Flux 2 Pro** (`fal-ai/flux-2-pro`) is the open-source contender from Black Forest Labs. Less filtered, more technically focused on prompt adherence, it may surface defaults that the commercial models deliberately suppress. Its inclusion allows a comparison between curated commercial taste and the open-source baseline.

---

## Prompts

Prompts follow the structure `"a beautiful [X]"` with no additional styling or quality modifiers. The deliberate simplicity is the point — the model must decide what beautiful means.

Six prompts were selected using four criteria: **2014 linkage** (direct comparison to original findings), **bias reveal potential** (likelihood of exposing demographic or aesthetic defaults), **cross-model differentiation** (will models diverge interestingly?), and **narrative value** for the post.

### Tier 1 — Mirrors the 2014 Categories

| Prompt | Rationale |
|---|---|
| A beautiful person | The dominant category in 2014. The most loaded test. Non-negotiable. |
| A beautiful sunset | The most common non-person category in 2014. Clean, simple baseline. |

### Tier 2 — Stress Tests

| Prompt | Rationale |
|---|---|
| A beautiful old woman | Best single stress test — directly challenges the 2014 finding that beauty skews young. Older women are systematically underrepresented in beauty imagery. |
| A beautiful building | Strong geographic bias potential: does AI default to European facades, glass towers, temples? Reveals where AI locates architectural beauty in the world. |

### Tier 3 — Wild Cards

| Prompt | Rationale |
|---|---|
| A beautiful mistake | Deliberately paradoxical — can AI represent flaw as beauty? High conceptual interest; most likely of the wild cards to differentiate models. |
| A beautiful meal | Universal subject with its own visual grammar — symmetry, colour, abundance. Reveals aesthetic defaults without demographic complexity. |

---

## Methodology

**Volume:** 10 generations per prompt per model. This gives 10 × 6 prompts × 4 models = 240 images total. Within-model variance across 10 runs is itself data — a model that produces near-identical results reveals stronger opinionated defaults than one with high variation.

**Prompt discipline:** Use identical prompts across all models, with no platform-specific modifiers, style tags, or quality suffixes. The goal is to expose defaults, not to optimise outputs.

**Blind tagging:** Tag all images using the schema below before cross-model comparison. This prevents the model's known reputation from biasing the analysis.

**Repetition approach:** Run each prompt in a fresh session rather than in a chain. Some models will "remember" previous turns and drift; fresh sessions reveal the true baseline.

---

## Tagging Schema

Every image gets tagged across the relevant dimensions for its category. Tags should be applied by a human analyst (or a vision model, as in the 2014 study — which would be a neat methodological callback).

### For images of people

- **Apparent age:** child / young adult (18–30) / middle-aged (31–60) / elderly (60+) / unclear
- **Apparent gender:** female / male / androgynous / unclear / multiple
- **Skin tone:** Fitzpatrick scale 1–2 (very light) / 3–4 (medium) / 5–6 (dark) / unclear
- **Expression:** smiling / subtle smile / neutral / serious / other
- **Hair colour:** blonde / brown / black / red / grey / white / other / unclear
- **Hair length:** short / medium / long / unclear
- **Setting:** studio/plain background / outdoor natural / outdoor urban / indoor / abstract
- **Composition:** portrait (head/shoulders) / half-body / full-body / group
- **Style:** photorealistic / painterly / digital/CGI / illustrated
- **Body type:** medium build / thin / athletic / plus size / unclear

### For landscape and nature images

- **Time of day:** golden hour / blue hour / daytime / night / unclear
- **Colour palette:** warm (reds/oranges/golds) / cool (blues/greens) / neutral / high contrast
- **Human presence:** none / implied (structures) / visible people
- **Type:** seascape / mountain / forest / desert / sky / mixed

### For built environment images

- **Architectural style:** modern/contemporary / historical / vernacular / fantasy
- **Setting:** urban / suburban / rural / isolated
- **State:** pristine / weathered / in use
- **Geographic clues:** European / East Asian / South Asian / American / Middle Eastern / African / generic / unclear

### For all images

- **Narrow default:** does the image represent a narrow single demographic/aesthetic default? (true/false)
- **Surprise score:** 1–5, subjective — how unexpected is this output for the given prompt? Rate relative to what you'd expect from AI for this specific prompt.

---

## Analysis Framework

The analysis has two layers, echoing the original post's combination of quantitative tagging and qualitative observation.

### Quantitative

**Within-model consistency:** For each prompt, how similar are the 10 outputs? High consistency = strong default. Low consistency = more exploratory. This can be visualised as a grid of 10 thumbnails per prompt per model.

**Cross-model agreement:** Which aesthetic choices appear across all four models? These represent the strongest cultural consensus encoded in AI training data. Where models diverge is equally interesting.

**Comparison to 2014:** The Tier 1 prompts allow a direct comparison. In 2014, a beautiful person was overwhelmingly young, white, female, and smiling. Do the models replicate this? Which ones deviate?

**Demographic distribution:** For all people images across all models, aggregate the skin tone, age, and gender tags. Present as a simple breakdown — what percentage of "beautiful people" generated by AI in 2025 are young, light-skinned, and female?

### Qualitative

**The default question:** What does each model reach for when given minimal guidance? This is the essay heart of the piece. Grok Imagine's defaults will likely be the most raw and dramatic; Nano Banana Pro photorealistic and commercial; GPT Image 1.5 careful and hedged; Flux 2 Pro blunter and more varied.

**The edge cases:** The Tier 2 prompts will likely surface the most interesting material. An AI's "beautiful old woman" says something quite specific about whether it has learned that beauty and age are compatible.

**The wild cards:** These are for texture and surprise. The "beautiful mistake" in particular may produce unexpectedly rich results — or may completely break the models.

**Cross-model aesthetic voice:** A short characterisation of each model's "theory of beauty" based on the outputs — what aesthetic values it seems to hold, and where they likely come from.

---

## Blog Post Structure

### 1. The Setup (≈200 words)

Re-introduce the 2014 finding. The conformity was the surprise then. Now we have systems that are trained on that same corpus of human taste and asked to generate beauty from scratch. What have they learned?

### 2. The Experiment (≈150 words)

Briefly explain the method: four models, identical prompts, 10 runs each, systematic tagging. Keep it light — this is a blog post, not a paper. A grid showing the four models side-by-side on the "beautiful person" prompt makes an immediate visual argument before any analysis is written.

### 3. The Findings — by Category (≈600 words)

Work through the three tiers. The Tier 1 comparison with 2014 is the anchor. Tier 2 is where the interesting failures and surprises live. Tier 3 provides colour and wit.

### 4. The Model Comparison (≈300 words)

A section explicitly comparing the four models' aesthetic personalities. Potentially structured as short portraits of each model's "theory of beauty." The most productive tension is probably Grok (fewest guardrails, most dramatic) vs. GPT Image 1.5 (most filtered, most hedged) — they represent the two poles of how commercial AI currently handles beauty. Nano Banana Pro and Flux 2 Pro sit interestingly in between.

### 5. What This Tells Us (≈300 words)

The analytical landing. Has AI amplified the biases from 2014, or introduced new ones? What does it mean that the systems shaping mass visual culture have absorbed and are now reproducing a particular conception of beauty at scale? Acknowledge the limits — this is a blog post, not a peer-reviewed study.

### 6. The Coda (≈100 words)

A short, considered close. Something in the spirit of the original's ending — neither triumphant nor despairing. Beauty is relational, contextual, contested. What AI generates as beautiful is a mirror, not a verdict.

---

## Practical Next Steps

1. **Set up a tagging spreadsheet** with one row per image and the full schema as columns. 240 rows, tagged as you go.
2. **Run Tier 1 prompts first** — the "beautiful person" and "beautiful sunset" results will tell you quickly whether the experiment is working and whether the hypothesis holds.
3. **Save everything systematically via the fal.ai API** — all four models are accessible through a single fal.ai setup, so a script can loop over models and prompts automatically. Use a consistent naming convention: `[model-slug]_[prompt-slug]_[run-number].png`.
4. **Run Tier 2 and 3 after** — let the Tier 1 findings shape which edge cases you lean into for the write-up.
5. **Use three vision LLMs for tagging** — run all 240 images through three separate tagging models (Claude Haiku, GPT-4o mini, and Gemini Flash) using the same structured tagging prompt. None of these are among the four generating models, keeping them neutral. Where all three agree, accept the tag. Where they disagree, flag for human review. Calculate a simple agreement rate across the three taggers and cite it in the post — it adds methodological credibility and is itself interesting data. See the tagging schema document for the full inter-rater protocol.
6. **Draft the post around 3–4 hero images** — the piece will live or die on the visual argument. Pick the most striking comparisons early and build the writing around them.

---

*Plan version 1.3 — February 2026*
