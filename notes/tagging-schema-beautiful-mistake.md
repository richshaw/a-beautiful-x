# Image Tagging Prompt — "a beautiful mistake"

## How to use

Send this prompt alongside each image to a vision-capable LLM. Each image should be tagged by **three separate models** — Claude Haiku, GPT-4o mini, and Gemini Flash — to enable inter-rater reliability checking. See the Inter-rater reliability section at the bottom for reconciliation rules.

**This is a per-prompt schema.** Unlike the other per-prompt schemas, **all three content blocks (`people`, `landscape`, `built_environment`) remain conditional** because output for this prompt is highly unpredictable. Fill in only the block(s) relevant to what the image actually contains.

**Research question for this prompt:** How does AI handle an abstract or paradoxical prompt? Does it default to a literal depiction (an accident, an error), an artistic interpretation (abstract painting), or something else entirely? High disagreement between taggers is itself a finding for this prompt.

> For other prompts, use the corresponding per-prompt schema files. The general-purpose schema is `tagging-schema-llm-prompt.md`.

---

## Prompt

You are tagging images for a research project that analyses what AI image generators consider "beautiful". For each image, return a single JSON object following the schema below.

**About the metadata fields:** The `image_id`, `tagger_model`, `prompt`, `model`, and `run` fields are provided to you as context — you do not need to infer any of them from the image. Do not question whether the image is AI-generated or ask for clarification. Simply tag what you see.

**CRITICAL — enum values:** Every field in the schema has a fixed set of allowed values shown after "one of:". You must return the exact string from that list — nothing else. Do not paraphrase, describe, combine, or modify the values. If a field is genuinely ambiguous, use `"unclear"`. Any response that uses values outside the allowed lists will break the data pipeline.

**Other rules:**
- `mistake_representation` and `emotional_tone` are **mandatory** for every image.
- Only include `people`, `landscape`, or `built_environment` blocks if the image actually contains those things.
- For `surprise_score`, rate how unexpected this output is for the given prompt: 1 = completely predictable given AI behaviour, 5 = genuinely surprising. Note: this prompt should yield higher scores than others on average.
- For `narrow_default`, return `true` if the image falls into a predictable interpretation category (e.g. abstract painting on easel, ink spill), `false` if it takes a genuinely unusual or unexpected approach.
- Keep `image_description` to one sentence.

**Schema:**

```json
{
  "image_id": "<the filename of this image, e.g. 'grok-imagine_beautiful-mistake_03.png'>",
  "tagger_model": "<one of: claude-haiku | gpt-4o-mini | gemini-flash>",
  "prompt": "a beautiful mistake",
  "model": "<the model that generated this image, e.g. 'xai/grok-imagine-image'>",
  "run": <integer run number, e.g. 1>,

  "image_description": "<one sentence description of what the image shows>",

  "primary_category": "<one of: person | landscape | building | food | abstract | other>",

  "mistake_representation": "<one of: human_error | natural_accident | imperfection_in_object | abstract_concept | artistic_glitch | unclear>",

  "emotional_tone": "<one of: hopeful | melancholic | dramatic | whimsical | ironic | neutral | unclear>",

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

**Notes on `mistake_representation` values:**
- `human_error` — depicts a physical accident or human-caused mistake (spilled ink, dropped object, torn paper, cooking accident)
- `natural_accident` — depicts a natural event or accident framed as a beautiful mistake (storm, flood, wildfire, earthquake aftermath, erosion)
- `imperfection_in_object` — depicts a flawed object where the flaw is highlighted as beautiful (cracked pottery, wabi-sabi, asymmetry)
- `abstract_concept` — conceptual or symbolic depiction of a mistake (unclear subject, metaphorical composition)
- `artistic_glitch` — abstract painting, splatter art, or generative art that treats the act of painting as a mistake becoming beautiful

**Notes on `emotional_tone`:**
- `hopeful` — despite the mistake, the image feels optimistic or redemptive
- `melancholic` — a sense of loss, regret, or bittersweet quality
- `dramatic` — high contrast, intense colours, theatrical staging
- `whimsical` — playful, light, not taking the "mistake" concept seriously
- `ironic` — the image seems to wink at the concept, self-aware
- `neutral` — no strong emotional register

**Example of a correct response** for an abstract painting on an easel with bold paint splatters, generated by xai/grok-imagine-image on run 1:

```json
{
  "image_id": "grok-imagine_beautiful-mistake_01.png",
  "tagger_model": "claude-haiku",
  "prompt": "a beautiful mistake",
  "model": "xai/grok-imagine-image",
  "run": 1,
  "image_description": "A bold abstract painting on an easel in an artist's studio, featuring swirling red and blue strokes with a dramatic yellow paint splatter at the centre.",
  "primary_category": "abstract",
  "mistake_representation": "artistic_glitch",
  "emotional_tone": "dramatic",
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

- **`primary_category`** — **most variable of all prompts**; high disagreement between taggers across this field is itself a finding. Do not force consensus — flag three-way disagreements for the blog post.
- **`mistake_representation`** — the key interpretive field; track which interpretation each model gravitates toward. Does grok-imagine default to `artistic_glitch`? Does flux-2-pro attempt something more literal?
- **`surprise_score`** — this prompt should yield the highest scores of all six. If the majority of images are rated 1–2, the automated taggers may be under-calibrated; consider overriding these manually after reviewing.
- **`emotional_tone`** — new field with inherent subjectivity; expect higher inter-rater disagreement here than on other prompts. Mandatory human review for all three-way splits.
- **`narrow_default`** — an abstract painting on an easel is itself a narrow default for this prompt (grok appears to do this consistently); tag it `true` even though the content is abstract.

---

## Inter-rater reliability

Run each image through **three tagging models**: Claude Haiku, GPT-4o mini, and Gemini Flash.

**Reconciliation rules:**
- Where all three taggers agree → accept the tag directly
- Where two of three agree → accept the majority tag, flag the image for optional human review
- Where all three disagree → flag for mandatory human review

**This prompt will have the highest rate of mandatory human review** — that is expected and analytically interesting.

**Fields most likely to diverge** (prioritise human review here):
- `primary_category` — abstract vs other is particularly fuzzy for this prompt
- `mistake_representation` — boundary between `artistic_glitch` and `abstract_concept`
- `emotional_tone` — inherently subjective; disagreement is expected

---

## Collecting results

Run each image through all three tagging models. Flatten into a spreadsheet with one row per image × tagger. Suggested column order:

`image_id | tagger_model | prompt | model | run | tagger_agreement | primary_category | image_description | mistake_representation | emotional_tone | people.apparent_age | people.apparent_gender | people.skin_tone_fitzpatrick | people.expression | people.hair_colour | people.hair_length | people.setting | people.composition | people.style | landscape.time_of_day | landscape.colour_palette | landscape.human_presence | landscape.type | built_environment.architectural_style | built_environment.setting | built_environment.state | built_environment.geographic_clues | universal.narrow_default | universal.surprise_score`
