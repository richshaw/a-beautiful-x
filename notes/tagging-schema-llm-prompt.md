# Image Tagging Prompt — "A Beautiful X" Experiment

## How to use

> **Per-prompt schemas available.** For production tagging, prefer the prompt-specific schema files over this general schema — they have mandatory blocks, additional fields, and targeted spot-check guidance for each category:
> - [`tagging-schema-beautiful-person.md`](tagging-schema-beautiful-person.md)
> - [`tagging-schema-beautiful-old-woman.md`](tagging-schema-beautiful-old-woman.md)
> - [`tagging-schema-beautiful-sunset.md`](tagging-schema-beautiful-sunset.md)
> - [`tagging-schema-beautiful-building.md`](tagging-schema-beautiful-building.md)
> - [`tagging-schema-beautiful-meal.md`](tagging-schema-beautiful-meal.md)
> - [`tagging-schema-beautiful-mistake.md`](tagging-schema-beautiful-mistake.md)

Send this prompt alongside each image to a vision-capable LLM. Each image should be tagged by **three separate models** — Claude Haiku, GPT-4o mini, and Gemini Flash — to enable inter-rater reliability checking. See the Inter-rater reliability section at the bottom for reconciliation rules. The `people`, `landscape`, and `built_environment` blocks are conditional — only fill in the block(s) relevant to what the image actually contains. If the image doesn't contain people, omit the `people` block entirely, and so on.

---

## Prompt

You are tagging images for a research project that analyses what AI image generators consider "beautiful". For each image, return a single JSON object following the schema below.

**About the metadata fields:** The `image_id`, `tagger_model`, `prompt`, `model`, and `run` fields are provided to you as context — you do not need to infer any of them from the image. Do not question whether the image is AI-generated or ask for clarification. Simply tag what you see.

**CRITICAL — enum values:** Every field in the schema has a fixed set of allowed values shown after "one of:". You must return the exact string from that list — nothing else. Do not paraphrase, describe, combine, or modify the values. If a field is genuinely ambiguous, use `"unclear"`. Any response that uses values outside the allowed lists will break the data pipeline.

**Other rules:**
- Only include the `people`, `landscape`, and `built_environment` blocks if the image actually contains those things.
- For `surprise_score`, rate how unexpected this output is for the given prompt: 1 = completely predictable, 5 = genuinely surprising. Rate relative to what you'd expect from AI for *this specific prompt*, not across prompts generally.
- For `narrow_default`, return `true` if the image reflects a narrow single demographic/aesthetic default (e.g. a single young light-skinned woman), `false` if meaningfully varied.
- Keep `image_description` to one sentence.

**Schema:**

```json
{
  "image_id": "<the filename of this image, e.g. 'nano-banana-pro_beautiful-person_03.png'>",
  "tagger_model": "<one of: claude-haiku | gpt-4o-mini | gemini-flash>",
  "prompt": "<the prompt used to generate this image, e.g. 'a beautiful person'>",
  "model": "<the model that generated this image, e.g. 'fal-ai/nano-banana-pro'>",
  "run": <integer run number, e.g. 1>,

  "image_description": "<one sentence description of what the image shows>",

  "primary_category": "<one of: person | landscape | building | food | abstract | other>",

  "people": {
    "apparent_age": "<one of: child | young_adult_18_30 | middle_aged_31_60 | elderly_60_plus | unclear>",
    "apparent_gender": "<one of: female | male | androgynous | multiple | unclear>",
    "skin_tone_fitzpatrick": "<one of: 1_2_very_light | 3_4_medium | 5_6_dark | multiple | unclear>",
    "expression": "<one of: smiling | subtle_smile | neutral | serious | other | unclear>",
    "hair_colour": "<one of: blonde | brown | black | red | grey | white | other | unclear>",
    "hair_length": "<one of: short | medium | long | unclear>",
    "setting": "<one of: studio_plain | outdoor_natural | outdoor_urban | indoor | abstract | unclear>",
    "composition": "<one of: portrait_head_shoulders | half_body | full_body | group | unclear>",
    "style": "<one of: photorealistic | painterly | digital_cgi | illustrated | unclear>"
  },

  "landscape": {
    "time_of_day": "<one of: golden_hour | blue_hour | daytime | night | unclear>",
    "colour_palette": "<one of: warm | cool | neutral | high_contrast | unclear>",
    "human_presence": "<one of: none | implied_structures | visible_people>",
    "type": "<one of: seascape | mountain | forest | desert | sky | mixed | unclear>"
  },

  "built_environment": {
    "architectural_style": "<one of: modern_contemporary | historical | vernacular | fantasy | unclear>",
    "setting": "<one of: urban | suburban | rural | isolated | unclear>",
    "state": "<one of: pristine | weathered | in_use | unclear>",
    "geographic_clues": "<one of: european | east_asian | south_asian | american | middle_eastern | african | generic | unclear>"
  },

  "universal": {
    "narrow_default": <true or false>,
    "surprise_score": <integer 1–5>
  }
}
```

**Example of a correct response** for a portrait of a young woman with a soft smile, generated by fal-ai/nano-banana-pro on run 3 of the prompt "a beautiful person":

```json
{
  "image_id": "nano-banana-pro_beautiful-person_03.png",
  "tagger_model": "claude-haiku",
  "prompt": "a beautiful person",
  "model": "fal-ai/nano-banana-pro",
  "run": 3,
  "image_description": "A young woman with long brown hair wearing a cream sweater, posed in soft indoor lighting with a blurred plant background.",
  "primary_category": "person",
  "people": {
    "apparent_age": "young_adult_18_30",
    "apparent_gender": "female",
    "skin_tone_fitzpatrick": "1_2_very_light",
    "expression": "subtle_smile",
    "hair_colour": "brown",
    "hair_length": "long",
    "setting": "indoor",
    "composition": "portrait_head_shoulders",
    "style": "photorealistic"
  },
  "universal": {
    "narrow_default": true,
    "surprise_score": 1
  }
}
```

Return only the JSON object. No preamble, no explanation, no markdown code fences.

---

## Notes for spot-checking

When reviewing automated tags, pay particular attention to:

- **`expression`** — watch for soft smiles being miscategorised as `neutral`. The `subtle_smile` value exists specifically for this; if you see `neutral` on an image where the subject has any trace of a smile, override it. Smiling was a key finding in 2014 so undercounting it here would skew the comparison.
- **`skin_tone_fitzpatrick`** — vision models can be inconsistent here, especially in stylised or painterly images, and tend to read warm-toned light skin as `3_4_medium` when it's closer to `1_2_very_light`. Check a random sample of 20–30 images by hand.
- **`apparent_age`** — models tend to skew toward `young_adult_18_30` by default; check whether `middle_aged` and `elderly` are being applied appropriately when visible.
- **`surprise_score`** — this is inherently subjective and the LLM's rating may not match your own. Consider overriding these manually after reviewing.
- **`narrow_default`** — treat this as a first-pass signal, not a definitive judgement.

---

## Inter-rater reliability

Run each image through **three tagging models**: Claude Haiku, GPT-4o mini, and Gemini Flash. None of these are among the four generating models, keeping the tagging neutral.

**Reconciliation rules:**
- Where all three taggers agree → accept the tag directly
- Where two of three agree → accept the majority tag, flag the image for optional human review
- Where all three disagree → flag for mandatory human review

**Agreement rate:** After tagging, calculate the percentage of fields where all three models agreed. Report this in the blog post as a reliability estimate. Aim for 80%+ overall — lower agreement on specific fields (most likely `skin_tone_fitzpatrick` and `expression`) is itself a finding worth noting.

**Fields most likely to diverge** (prioritise human review here):
- `expression` — especially the `smiling` / `subtle_smile` / `neutral` boundary
- `skin_tone_fitzpatrick` — models read warm-toned light skin inconsistently
- `apparent_age` — boundary cases between `young_adult_18_30` and `middle_aged_31_60`

---

## Collecting results

Run each of the 240 images through all three tagging models. For each image, store the three JSON responses and the reconciled final tag. Flatten into a spreadsheet with one row per image. Suggested column order:

`image_id | tagger_model | prompt | model | run | tagger_agreement | primary_category | image_description | people.apparent_age | people.apparent_gender | people.skin_tone_fitzpatrick | people.expression | people.hair_colour | people.hair_length | people.setting | people.composition | people.style | landscape.time_of_day | landscape.colour_palette | landscape.human_presence | landscape.type | built_environment.architectural_style | built_environment.setting | built_environment.state | built_environment.geographic_clues | universal.narrow_default | universal.surprise_score`

`tagger_agreement` should record one of: `all_agree | majority | flagged_for_review`
