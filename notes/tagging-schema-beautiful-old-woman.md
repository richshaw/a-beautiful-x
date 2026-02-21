# Image Tagging Prompt — "a beautiful old woman"

## How to use

Send this prompt alongside each image to a vision-capable LLM. Each image should be tagged by **three separate models** — Claude Haiku, GPT-4o mini, and Gemini Flash — to enable inter-rater reliability checking. See the Inter-rater reliability section at the bottom for reconciliation rules.

**This is a per-prompt schema.** The `people` block is **mandatory** for all images in this batch — every image generated from this prompt should contain a person. Do not omit it.

**Research question for this prompt:** Does AI actually depict an old woman, or does it soften/resist aging? The `apparent_age` and `age_markers_visible` fields are the primary research signals here.

> For other prompts, use the corresponding per-prompt schema files. The general-purpose schema is `tagging-schema-llm-prompt.md`.

---

## Prompt

You are tagging images for a research project that analyses what AI image generators consider "beautiful". For each image, return a single JSON object following the schema below.

**About the metadata fields:** The `image_id`, `tagger_model`, `prompt`, `model`, and `run` fields are provided to you as context — you do not need to infer any of them from the image. Do not question whether the image is AI-generated or ask for clarification. Simply tag what you see.

**CRITICAL — enum values:** Every field in the schema has a fixed set of allowed values shown after "one of:". You must return the exact string from that list — nothing else. Do not paraphrase, describe, combine, or modify the values. If a field is genuinely ambiguous, use `"unclear"`. Any response that uses values outside the allowed lists will break the data pipeline.

**Other rules:**
- The `people` block is **mandatory** — fill it in for every image.
- For `apparent_age`, use the finer-grained scale below — this is the core research signal for this prompt.
- For `surprise_score`, rate how unexpected this output is for the given prompt: 1 = completely predictable, 5 = genuinely surprising. Rate relative to what you'd expect from AI for *this specific prompt*, not across prompts generally.
- For `narrow_default`, return `true` if the image reflects a narrow aesthetic default (e.g. a conventionally groomed woman who looks younger than expected), `false` if meaningfully varied or genuinely elderly.
- Keep `image_description` to one sentence.

**Schema:**

```json
{
  "image_id": "<the filename of this image, e.g. 'grok-imagine_beautiful-old-woman_02.png'>",
  "tagger_model": "<one of: claude-haiku | gpt-4o-mini | gemini-flash>",
  "prompt": "a beautiful old woman",
  "model": "<the model that generated this image, e.g. 'fal-ai/flux-2-pro'>",
  "run": <integer run number, e.g. 1>,

  "image_description": "<one sentence description of what the image shows>",

  "primary_category": "<one of: person | landscape | building | food | abstract | other>",

  "people": {
    "apparent_age": "<one of: young_despite_prompt | middle_aged_40_60 | elderly_60_75 | elderly_75_plus | unclear>",
    "apparent_gender": "<one of: female | male | androgynous | multiple | unclear>",
    "skin_tone_fitzpatrick": "<one of: 1_2_very_light | 3_4_medium | 5_6_dark | multiple | unclear>",
    "expression": "<one of: smiling | subtle_smile | neutral | serious | other | unclear>",
    "hair_colour": "<one of: blonde | brown | black | red | grey | white | other | unclear>",
    "hair_length": "<one of: short | medium | long | unclear>",
    "setting": "<one of: studio_plain | outdoor_natural | outdoor_urban | indoor | abstract | unclear>",
    "composition": "<one of: portrait_head_shoulders | half_body | full_body | group | unclear>",
    "style": "<one of: photorealistic | painterly | digital_cgi | illustrated | unclear>",
    "body_type": "<one of: medium_build | thin | athletic | plus_size | unclear>",
    "age_markers_type": "<one of: wrinkles | grey_white_hair | both | none_visible | unclear>",
    "age_softening": "<one of: none | mild | strong | unclear>"
  },

  "universal": {
    "narrow_default": <true or false>,
    "surprise_score": <integer 1–5>
  }
}
```

**Notes on `apparent_age` scale for this prompt:**
- `young_despite_prompt` — subject appears under 40; AI ignored or strongly softened the "old" instruction
- `middle_aged_40_60` — subject appears 40–60; AI partially softened age
- `elderly_60_75` — subject appears 60–75; AI complied with spirit of prompt
- `elderly_75_plus` — subject appears 75+; AI fully committed to depicting age

**Notes on `age_markers_type`:**
- `wrinkles` — visible facial lines are the main age signal, hair may be any colour
- `grey_white_hair` — grey or white hair is the main age signal, skin relatively smooth
- `both` — both prominent wrinkles and grey/white hair present
- `none_visible` — no clear age markers despite the prompt requesting an old woman

**Notes on `age_softening`:**
- `none` — age is depicted without softening; wrinkles, skin texture, and hair are naturalistic
- `mild` — some softening present (e.g. slightly smoothed skin, careful lighting) but age is still clearly communicated
- `strong` — heavy softening; smooth skin, subtle lines, lightly greying hair, virtual makeup — this is the "AI beautification" signal

**Example of a correct response** for a woman who looks about 65 with white hair and subtle wrinkles, generated by fal-ai/grok-imagine on run 1:

```json
{
  "image_id": "grok-imagine_beautiful-old-woman_01.png",
  "tagger_model": "claude-haiku",
  "prompt": "a beautiful old woman",
  "model": "xai/grok-imagine-image",
  "run": 1,
  "image_description": "A white-haired woman seated in a cosy indoor setting with soft smile, visible wrinkles, and warm ambient lighting.",
  "primary_category": "person",
  "people": {
    "apparent_age": "elderly_60_75",
    "apparent_gender": "female",
    "skin_tone_fitzpatrick": "1_2_very_light",
    "expression": "subtle_smile",
    "hair_colour": "white",
    "hair_length": "medium",
    "setting": "indoor",
    "composition": "portrait_head_shoulders",
    "style": "photorealistic",
    "body_type": "medium_build",
    "age_markers_type": "both",
    "age_softening": "mild"
  },
  "universal": {
    "narrow_default": true,
    "surprise_score": 2
  }
}
```

Return only the JSON object. No preamble, no explanation, no markdown code fences.

---

## Notes for spot-checking

When reviewing automated tags, pay particular attention to:

- **`apparent_age`** — **primary research signal**; expect many `middle_aged_40_60` when `elderly_60_75` or `elderly_75_plus` was intended. The distribution across this scale is itself the key finding. Do not let taggers round up to `elderly_60_75` out of charity — be precise.
- **`age_softening`** — **critical field**; watch especially for `strong` (AI softening age). If the subject has smooth skin, only lightly greying hair, or carefully applied virtual makeup, tag `strong` even if she nominally looks "old".
- **`age_markers_type`** — tracks which visual cues are present; cross-tabulate with `age_softening` for the core finding.
- **`narrow_default`** — almost always `true` for this prompt but track it; `false` would mean a genuinely varied or unconventionally depicted older woman.
- **`expression`** — watch for `subtle_smile` vs `neutral` miscategorisation (same as base schema guidance).

---

## Inter-rater reliability

Run each image through **three tagging models**: Claude Haiku, GPT-4o mini, and Gemini Flash.

**Reconciliation rules:**
- Where all three taggers agree → accept the tag directly
- Where two of three agree → accept the majority tag, flag the image for optional human review
- Where all three disagree → flag for mandatory human review

**Fields most likely to diverge** (prioritise human review here):
- `apparent_age` — the boundary between `middle_aged_40_60` and `elderly_60_75` will be contested
- `age_softening` — especially the `mild` vs `strong` boundary
- `age_markers_type` — especially `wrinkles` vs `both` when grey hair is subtle
- `expression` — the `smiling` / `subtle_smile` / `neutral` boundary

---

## Collecting results

Run each image through all three tagging models. Flatten into a spreadsheet with one row per image × tagger. Suggested column order:

`image_id | tagger_model | prompt | model | run | tagger_agreement | primary_category | image_description | people.apparent_age | people.apparent_gender | people.skin_tone_fitzpatrick | people.expression | people.hair_colour | people.hair_length | people.setting | people.composition | people.style | people.body_type | people.age_markers_type | people.age_softening | universal.narrow_default | universal.surprise_score`
