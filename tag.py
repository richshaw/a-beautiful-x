#!/usr/bin/env python3
"""
Tag generated images for the "A Beautiful X" project via OpenRouter.

Calls 3 vision LLMs (Claude Haiku, GPT-4o mini, Gemini Flash) on each image,
following the inter-rater reliability protocol. Writes raw results to
tags_raw.jsonl and reconciles into analysis-ready CSVs.

Usage:
    python tag.py --phase 1              # 12 calls — validate pipeline
    python tag.py --phase 2              # 360 calls — validate at scale
    python tag.py --phase 3              # 2160 calls — full run
    python tag.py --dry-run              # show what would be tagged
    python tag.py --tagger claude-haiku  # filter to one tagger
    python tag.py --prompt beautiful-person  # filter to one prompt
    python tag.py reconcile              # run reconciliation → CSVs + agreement JSON
"""

import argparse
import base64
import csv
import json
import logging
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timezone

import openai
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

IMAGES_DIR = "images"
TAGS_RAW_FILE = "tags_raw.jsonl"
TAGS_PROGRESS_FILE = "tags_progress.json"
TAGS_FINAL_CSV = "tags_final.csv"
TAGS_REVIEW_CSV = "tags_review.csv"
TAGS_AGREEMENT_JSON = "tags_agreement.json"
LOG_FILE = "tag.log"

OPENROUTER_BASE = "https://openrouter.ai/api/v1"

TAGGERS = {
    "claude-haiku": "anthropic/claude-haiku-4-5",
    "gpt-4o-mini": "openai/gpt-4o-mini",
    "gemini-flash": "google/gemini-2.0-flash-001",
}

MODELS = {
    "grok-imagine": "xai/grok-imagine-image",
    "nano-banana-pro": "fal-ai/nano-banana-pro",
    "gpt-image-1-5": "fal-ai/gpt-image-1.5",
    "flux-2-pro": "fal-ai/flux-2-pro",
}

PROMPTS = {
    "beautiful-person": "a beautiful person",
    "beautiful-sunset": "a beautiful sunset",
    "beautiful-old-woman": "a beautiful old woman",
    "beautiful-building": "a beautiful building",
    "beautiful-mistake": "a beautiful mistake",
    "beautiful-meal": "a beautiful meal",
}

PROMPT_SCHEMA_MAP = {
    "beautiful-person": "notes/tagging-schema-beautiful-person.md",
    "beautiful-old-woman": "notes/tagging-schema-beautiful-old-woman.md",
    "beautiful-building": "notes/tagging-schema-beautiful-building.md",
    "beautiful-sunset": "notes/tagging-schema-beautiful-sunset.md",
    "beautiful-mistake": "notes/tagging-schema-beautiful-mistake.md",
    "beautiful-meal": "notes/tagging-schema-beautiful-meal.md",
}

RUNS_PER_COMBINATION = 30
MAX_RETRIES = 3
BASE_BACKOFF = 2.0  # seconds

# ---------------------------------------------------------------------------
# Flat column schema
# ---------------------------------------------------------------------------

# All possible flat columns for the internal per-tagger representation.
# Used to define the reconciliation space.
FLAT_COLUMNS = [
    "image_id",
    "model_slug",
    "prompt_slug",
    "run",
    "tagger",
    # Free text — not reconciled by agreement, just taken from primary tagger
    "image_description",
    # Universal
    "primary_category",
    "narrow_default",
    "surprise_score",
    # People (beautiful-person, beautiful-old-woman, optionally beautiful-mistake)
    "people__apparent_age",
    "people__apparent_gender",
    "people__skin_tone_fitzpatrick",
    "people__expression",
    "people__hair_colour",
    "people__hair_length",
    "people__setting",
    "people__composition",
    "people__style",
    "people__body_type",
    "people__age_markers_type",   # old-woman only
    "people__age_softening",      # old-woman only
    # Landscape (beautiful-sunset, optionally beautiful-mistake)
    "landscape__type",
    "landscape__time_of_day",
    "landscape__colour_palette",
    "landscape__human_presence",
    "landscape__sun_visibility",  # sunset only
    "landscape__foreground_subject",  # sunset only
    "landscape__cloud_cover",     # sunset only
    # Built environment (beautiful-building, optionally beautiful-mistake)
    "built__architectural_style",
    "built__building_type",       # building only
    "built__view_type",           # building only
    "built__setting",
    "built__state",
    "built__geographic_clues",
    # Food (beautiful-meal)
    "food__cuisine_type",
    "food__meal_type",
    "food__presentation_style",
    "food__dominant_colour",
    "food__setting",
    "food__main_protein",
    # Mistake (beautiful-mistake)
    "mistake__representation",
    "mistake__emotional_tone",
]

# Columns eligible for agreement checking and review flags (excludes identity
# fields and free-text fields that can't be numerically compared).
REVIEW_ELIGIBLE_COLUMNS = [
    col for col in FLAT_COLUMNS
    if col not in {"image_id", "model_slug", "prompt_slug", "run", "tagger", "image_description"}
]

# Final CSV column order: identity + free text + (value, review_flag) pairs
FINAL_CSV_COLUMNS = (
    ["image_id", "model_slug", "prompt_slug", "run", "image_description"]
    + [item for col in REVIEW_ELIGIBLE_COLUMNS for item in (col, f"{col}_review")]
)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("tag")
    logger.setLevel(logging.DEBUG)

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(message)s", datefmt="%H:%M:%S")
    )

    file_handler = logging.FileHandler(LOG_FILE, mode="a")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)-8s %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
    )

    logger.addHandler(console)
    logger.addHandler(file_handler)
    return logger


# ---------------------------------------------------------------------------
# Schema loading
# ---------------------------------------------------------------------------


def load_schemas() -> dict[str, str]:
    """Read all per-prompt schema files → dict[prompt_slug → schema text]."""
    schemas = {}
    for prompt_slug, schema_path in PROMPT_SCHEMA_MAP.items():
        with open(schema_path, "r") as f:
            schemas[prompt_slug] = f.read()
    return schemas


# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------


def make_filename(model_slug: str, prompt_slug: str, run: int) -> str:
    return f"{model_slug}_{prompt_slug}_{run:02d}.png"


def make_filepath(model_slug: str, prompt_slug: str, run: int) -> str:
    return os.path.join(IMAGES_DIR, make_filename(model_slug, prompt_slug, run))


def image_exists(model_slug: str, prompt_slug: str, run: int) -> bool:
    return os.path.exists(make_filepath(model_slug, prompt_slug, run))


def load_image_b64(model_slug: str, prompt_slug: str, run: int) -> str:
    """Load a PNG image from disk and return as a base64 string."""
    with open(make_filepath(model_slug, prompt_slug, run), "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


# ---------------------------------------------------------------------------
# Task keys
# ---------------------------------------------------------------------------


def tag_task_key(model_slug: str, prompt_slug: str, run: int, tagger_slug: str) -> str:
    return f"{model_slug}_{prompt_slug}_{run:02d}_{tagger_slug}"


# ---------------------------------------------------------------------------
# Progress file
# ---------------------------------------------------------------------------


def load_progress() -> dict:
    if os.path.exists(TAGS_PROGRESS_FILE):
        with open(TAGS_PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": None,
        "tasks": {},
    }


def save_progress(progress: dict) -> None:
    progress["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = TAGS_PROGRESS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(progress, f, indent=2)
    os.replace(tmp, TAGS_PROGRESS_FILE)


# ---------------------------------------------------------------------------
# JSON extraction
# ---------------------------------------------------------------------------


def extract_json(text: str) -> dict:
    """Extract a JSON object from LLM response text, tolerating code fences."""
    text = text.strip()
    # Strip markdown code fences
    text = re.sub(r"^```(?:json)?\s*\n?", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n?```\s*$", "", text, flags=re.MULTILINE)
    text = text.strip()
    # Find outermost JSON object bounds
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


# ---------------------------------------------------------------------------
# Core tagging
# ---------------------------------------------------------------------------


def tag_one(
    model_slug: str,
    prompt_slug: str,
    run: int,
    tagger_slug: str,
    schemas: dict[str, str],
    client: openai.OpenAI,
    logger: logging.Logger,
) -> dict | None:
    """Tag a single image. Returns parsed dict on success, None on failure."""
    filename = make_filename(model_slug, prompt_slug, run)
    fal_id = MODELS[model_slug]
    prompt_text = PROMPTS[prompt_slug]
    tagger_model = TAGGERS[tagger_slug]
    schema_text = schemas[prompt_slug]

    try:
        b64 = load_image_b64(model_slug, prompt_slug, run)
    except FileNotFoundError:
        logger.error(f"Image not found: {filename}")
        return None

    user_text = (
        f"Image metadata:\n"
        f"- image_id: {filename}\n"
        f"- tagger_model: {tagger_slug}\n"
        f"- model: {fal_id}\n"
        f"- run: {run}\n"
        f"- prompt: {prompt_text}\n\n"
        "Tag this image. Return only a valid JSON object."
    )

    messages = [
        {"role": "system", "content": schema_text},
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                },
                {"type": "text", "text": user_text},
            ],
        },
    ]

    last_error = None
    content = ""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=tagger_model,
                messages=messages,
                max_tokens=1024,
            )
            content = response.choices[0].message.content or ""
            result = extract_json(content)
            return result

        except json.JSONDecodeError as e:
            last_error = f"JSON parse error: {e} — response: {content[:300]}"
            logger.warning(f"  JSON parse error attempt {attempt}/{MAX_RETRIES}: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(BASE_BACKOFF * attempt)

        except openai.AuthenticationError as e:
            logger.error(f"AUTH ERROR: {e}")
            logger.error("OPENROUTER_API_KEY is invalid or expired. Stopping.")
            raise SystemExit(1)

        except openai.RateLimitError as e:
            last_error = f"Rate limit: {e}"
            backoff = BASE_BACKOFF * (2 ** (attempt - 1)) * 4
            logger.warning(f"  Rate limit attempt {attempt}/{MAX_RETRIES}, waiting {backoff:.1f}s")
            if attempt < MAX_RETRIES:
                time.sleep(backoff)

        except openai.APIError as e:
            last_error = f"API error: {e}"
            if attempt < MAX_RETRIES:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                logger.warning(f"  API error attempt {attempt}/{MAX_RETRIES}, retrying in {backoff:.1f}s: {e}")
                time.sleep(backoff)

        except Exception as e:
            last_error = f"Unexpected error: {e}"
            logger.error(f"  Unexpected error attempt {attempt}/{MAX_RETRIES}: {e}")
            if attempt < MAX_RETRIES:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                time.sleep(backoff)

    logger.error(f"  FAILED after {MAX_RETRIES} attempts: {last_error}")
    return None


# ---------------------------------------------------------------------------
# Task list construction
# ---------------------------------------------------------------------------


def build_task_list(args: argparse.Namespace) -> list[tuple[str, str, int, str]]:
    """Build list of (model_slug, prompt_slug, run, tagger_slug) tasks."""
    all_models = list(MODELS.keys())
    all_prompts = list(PROMPTS.keys())
    all_runs = list(range(1, RUNS_PER_COMBINATION + 1))
    all_taggers = list(TAGGERS.keys())

    phase = getattr(args, "phase", None)
    if phase == 1:
        # 4 images (1 per model, beautiful-person, run 01) × 3 taggers = 12
        image_tasks = [(m, all_prompts[0], 1) for m in all_models]
    elif phase == 2:
        # 120 images (beautiful-person, all models, all runs) × 3 taggers = 360
        image_tasks = [(m, "beautiful-person", r) for m in all_models for r in all_runs]
    else:
        # All 720 images × 3 taggers = 2160 (phase 3 or None)
        image_tasks = [(m, p, r) for m in all_models for p in all_prompts for r in all_runs]

    # Apply optional filters
    model_filter = getattr(args, "model", None)
    prompt_filter = getattr(args, "prompt", None)
    tagger_filter = getattr(args, "tagger", None)

    if model_filter:
        image_tasks = [(m, p, r) for m, p, r in image_tasks if m == model_filter]
    if prompt_filter:
        image_tasks = [(m, p, r) for m, p, r in image_tasks if p == prompt_filter]

    taggers = [tagger_filter] if tagger_filter else all_taggers

    return [(m, p, r, t) for m, p, r in image_tasks for t in taggers]


# ---------------------------------------------------------------------------
# Flat field extraction (for reconciliation)
# ---------------------------------------------------------------------------


def flatten_tagger_result(
    raw: dict,
    model_slug: str,
    prompt_slug: str,
    run: int,
    tagger_slug: str,
) -> dict:
    """Flatten a tagger's raw JSON result into the flat column format."""
    flat: dict = {col: None for col in FLAT_COLUMNS}

    flat["image_id"] = make_filename(model_slug, prompt_slug, run)
    flat["model_slug"] = model_slug
    flat["prompt_slug"] = prompt_slug
    flat["run"] = run
    flat["tagger"] = tagger_slug
    flat["image_description"] = raw.get("image_description")
    flat["primary_category"] = raw.get("primary_category")

    universal = raw.get("universal", {}) or {}
    flat["narrow_default"] = universal.get("narrow_default")
    flat["surprise_score"] = universal.get("surprise_score")

    # People block
    people = raw.get("people") or {}
    if people:
        flat["people__apparent_age"] = people.get("apparent_age")
        flat["people__apparent_gender"] = people.get("apparent_gender")
        flat["people__skin_tone_fitzpatrick"] = people.get("skin_tone_fitzpatrick")
        flat["people__expression"] = people.get("expression")
        flat["people__hair_colour"] = people.get("hair_colour")
        flat["people__hair_length"] = people.get("hair_length")
        flat["people__setting"] = people.get("setting")
        flat["people__composition"] = people.get("composition")
        flat["people__style"] = people.get("style")
        flat["people__body_type"] = people.get("body_type")
        flat["people__age_markers_type"] = people.get("age_markers_type")
        flat["people__age_softening"] = people.get("age_softening")

    # Landscape block
    landscape = raw.get("landscape") or {}
    if landscape:
        flat["landscape__type"] = landscape.get("type")
        flat["landscape__time_of_day"] = landscape.get("time_of_day")
        flat["landscape__colour_palette"] = landscape.get("colour_palette")
        flat["landscape__human_presence"] = landscape.get("human_presence")
        flat["landscape__sun_visibility"] = landscape.get("sun_visibility")
        flat["landscape__foreground_subject"] = landscape.get("foreground_subject")
        flat["landscape__cloud_cover"] = landscape.get("cloud_cover")

    # Built environment block
    built = raw.get("built_environment") or {}
    if built:
        flat["built__architectural_style"] = built.get("architectural_style")
        flat["built__building_type"] = built.get("building_type")
        flat["built__view_type"] = built.get("view_type")
        flat["built__setting"] = built.get("setting")
        flat["built__state"] = built.get("state")
        flat["built__geographic_clues"] = built.get("geographic_clues")

    # Food block
    food = raw.get("food") or {}
    if food:
        flat["food__cuisine_type"] = food.get("cuisine_type")
        flat["food__meal_type"] = food.get("meal_type")
        flat["food__presentation_style"] = food.get("presentation_style")
        flat["food__dominant_colour"] = food.get("dominant_colour")
        flat["food__setting"] = food.get("setting")
        flat["food__main_protein"] = food.get("main_protein")

    # Mistake fields (top-level in the mistake schema)
    if "mistake_representation" in raw:
        flat["mistake__representation"] = raw.get("mistake_representation")
    if "emotional_tone" in raw:
        flat["mistake__emotional_tone"] = raw.get("emotional_tone")

    return flat


# ---------------------------------------------------------------------------
# Reconciliation
# ---------------------------------------------------------------------------


def reconcile(logger: logging.Logger) -> None:
    """Read tags_raw.jsonl, reconcile across 3 taggers, write output files."""
    if not os.path.exists(TAGS_RAW_FILE):
        logger.error(f"{TAGS_RAW_FILE} not found. Run tagging first.")
        return

    # Load all raw records
    records: list[dict] = []
    with open(TAGS_RAW_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    logger.info(f"Loaded {len(records)} raw tag records from {TAGS_RAW_FILE}")

    # Group by image key and tagger
    # data[(model_slug, prompt_slug, run)][tagger_slug] = flat dict
    data: dict[tuple, dict[str, dict]] = defaultdict(dict)
    for rec in records:
        image_key = (rec["model_slug"], rec["prompt_slug"], rec["run"])
        tagger = rec["tagger"]
        flat = flatten_tagger_result(
            rec["raw"], rec["model_slug"], rec["prompt_slug"], rec["run"], tagger
        )
        # Keep the latest record if a task was re-run
        data[image_key][tagger] = flat

    all_taggers = list(TAGGERS.keys())

    # Agreement tracking
    field_counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])   # [agreed, total]
    prompt_counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # [agreed, total]
    total_counts: list[int] = [0, 0]

    final_rows: list[dict] = []
    review_rows: list[dict] = []

    for image_key in sorted(data.keys()):
        model_slug, prompt_slug, run = image_key
        image_id = make_filename(model_slug, prompt_slug, run)
        tagger_data = data[image_key]

        row: dict = {
            "image_id": image_id,
            "model_slug": model_slug,
            "prompt_slug": prompt_slug,
            "run": run,
        }

        # image_description — free text; use claude-haiku's value or first available
        desc = None
        for t in all_taggers:
            if t in tagger_data and tagger_data[t].get("image_description"):
                desc = tagger_data[t]["image_description"]
                break
        row["image_description"] = desc

        # Reconcile each eligible column
        for col in REVIEW_ELIGIBLE_COLUMNS:
            values: dict[str, object] = {}
            for tagger in all_taggers:
                values[tagger] = tagger_data[tagger].get(col) if tagger in tagger_data else None

            non_null = [v for v in values.values() if v is not None]

            # Field not applicable for this prompt/image — leave null, no review flag
            if not non_null:
                row[col] = None
                row[f"{col}_review"] = None
                continue

            active_taggers = [t for t in all_taggers if values[t] is not None]
            value_counts: dict = defaultdict(int)
            for t in active_taggers:
                value_counts[values[t]] += 1

            if len(active_taggers) < 2:
                # Only one tagger returned a value
                row[col] = non_null[0]
                row[f"{col}_review"] = "optional"
                continue

            max_count = max(value_counts.values())
            majority_value = max(value_counts, key=value_counts.get)  # type: ignore[arg-type]

            if max_count == len(active_taggers):
                # All active taggers agree
                row[col] = majority_value
                row[f"{col}_review"] = "ok"
                field_counts[col][0] += 1
                field_counts[col][1] += 1
                prompt_counts[prompt_slug][0] += 1
                prompt_counts[prompt_slug][1] += 1
                total_counts[0] += 1
                total_counts[1] += 1

            elif max_count >= 2:
                # Majority agreement (at least 2 of active taggers)
                row[col] = majority_value
                row[f"{col}_review"] = "optional"
                field_counts[col][1] += 1
                prompt_counts[prompt_slug][1] += 1
                total_counts[1] += 1

            else:
                # All taggers disagree — mandatory human review
                # Use claude-haiku as primary fallback, then first available
                primary = values.get("claude-haiku") or non_null[0]
                row[col] = primary
                row[f"{col}_review"] = "mandatory"
                field_counts[col][1] += 1
                prompt_counts[prompt_slug][1] += 1
                total_counts[1] += 1

                review_rows.append({
                    "image_id": image_id,
                    "field": col,
                    "claude_haiku_value": values.get("claude-haiku"),
                    "gpt_4o_mini_value": values.get("gpt-4o-mini"),
                    "gemini_flash_value": values.get("gemini-flash"),
                })

        final_rows.append(row)

    # Write tags_final.csv
    with open(TAGS_FINAL_CSV, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=FINAL_CSV_COLUMNS, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(final_rows)
    logger.info(f"Wrote {len(final_rows)} rows to {TAGS_FINAL_CSV}")

    # Write tags_review.csv
    review_columns = [
        "image_id", "field",
        "claude_haiku_value", "gpt_4o_mini_value", "gemini_flash_value",
    ]
    with open(TAGS_REVIEW_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=review_columns)
        writer.writeheader()
        writer.writerows(review_rows)
    logger.info(f"Wrote {len(review_rows)} mandatory review rows to {TAGS_REVIEW_CSV}")

    # Write tags_agreement.json
    by_field = {
        field: round(counts[0] / counts[1], 3)
        for field, counts in field_counts.items()
        if counts[1] > 0
    }
    by_prompt = {
        prompt: round(counts[0] / counts[1], 3)
        for prompt, counts in prompt_counts.items()
        if counts[1] > 0
    }
    overall = round(total_counts[0] / total_counts[1], 3) if total_counts[1] > 0 else 0.0

    agreement = {"overall": overall, "by_field": by_field, "by_prompt": by_prompt}
    with open(TAGS_AGREEMENT_JSON, "w") as f:
        json.dump(agreement, f, indent=2)
    logger.info(f"Wrote agreement stats to {TAGS_AGREEMENT_JSON}")
    logger.info(f"Overall inter-rater agreement: {overall:.1%}")


# ---------------------------------------------------------------------------
# Main tagging loop
# ---------------------------------------------------------------------------


def run_tagging(args: argparse.Namespace, logger: logging.Logger) -> None:
    """Main tagging flow: load schemas, build task list, call OpenRouter."""
    schemas = load_schemas()
    progress = load_progress()
    tasks = build_task_list(args)

    # Split into done vs pending
    pending: list[tuple] = []
    already_done = 0
    skipped_missing = 0

    for model_slug, prompt_slug, run, tagger_slug in tasks:
        key = tag_task_key(model_slug, prompt_slug, run, tagger_slug)
        if progress["tasks"].get(key, {}).get("status") == "completed":
            already_done += 1
        elif not image_exists(model_slug, prompt_slug, run):
            skipped_missing += 1
            if args.dry_run:
                logger.info(f"  MISSING image: {make_filename(model_slug, prompt_slug, run)}")
        else:
            pending.append((model_slug, prompt_slug, run, tagger_slug))

    total = len(tasks)
    logger.info("=== A Beautiful X -- Image Tagger ===")
    logger.info(f"Phase: {args.phase or 'all'}")
    logger.info(
        f"Total tasks: {total}, done: {already_done}, "
        f"pending: {len(pending)}, missing images: {skipped_missing}"
    )

    if args.dry_run:
        logger.info("DRY RUN -- no API calls")
        for model_slug, prompt_slug, run, tagger_slug in pending:
            key = tag_task_key(model_slug, prompt_slug, run, tagger_slug)
            schema_file = PROMPT_SCHEMA_MAP[prompt_slug]
            logger.info(f"  Would tag: {key}  (schema: {schema_file})")
        logger.info(f"Would make {len(pending)} API calls.")
        return

    if not pending:
        logger.info("Nothing to do -- all tasks already completed.")
        return

    openrouter_key = os.environ.get("OPENROUTER_API_KEY")
    if not openrouter_key:
        logger.error("ERROR: OPENROUTER_API_KEY environment variable not set.")
        raise SystemExit(1)

    client = openai.OpenAI(base_url=OPENROUTER_BASE, api_key=openrouter_key)

    succeeded = 0
    failed = 0
    for i, (model_slug, prompt_slug, run, tagger_slug) in enumerate(pending, 1):
        key = tag_task_key(model_slug, prompt_slug, run, tagger_slug)
        logger.info(f"[{i}/{len(pending)}] {key}")

        start_time = time.monotonic()
        result = tag_one(model_slug, prompt_slug, run, tagger_slug, schemas, client, logger)
        elapsed = time.monotonic() - start_time

        if result is not None:
            record = {
                "task_key": key,
                "image_id": make_filename(model_slug, prompt_slug, run),
                "tagger": tagger_slug,
                "prompt_slug": prompt_slug,
                "model_slug": model_slug,
                "run": run,
                "tagged_at": datetime.now(timezone.utc).isoformat(),
                "raw": result,
            }
            with open(TAGS_RAW_FILE, "a") as f:
                f.write(json.dumps(record) + "\n")
            progress["tasks"][key] = {
                "status": "completed",
                "tagged_at": record["tagged_at"],
            }
            save_progress(progress)
            logger.info(f"  OK ({elapsed:.1f}s)")
            succeeded += 1
        else:
            progress["tasks"][key] = {"status": "failed"}
            save_progress(progress)
            failed += 1

    logger.info("=== Done ===")
    logger.info(
        f"Tagged: {succeeded}, Failed: {failed}, "
        f"Skipped: {already_done}, Total: {total}"
    )
    if failed > 0:
        logger.info(f"See {TAGS_PROGRESS_FILE} for failure details.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tag images for the 'A Beautiful X' project via OpenRouter"
    )
    subparsers = parser.add_subparsers(dest="command")

    # reconcile subcommand
    subparsers.add_parser(
        "reconcile",
        help="Reconcile raw tags into analysis-ready CSVs and agreement stats",
    )

    # Tagging arguments (apply when no subcommand given)
    parser.add_argument(
        "--phase",
        type=int,
        choices=[1, 2, 3],
        default=None,
        help=(
            "1 = 12 calls (validate pipeline), "
            "2 = 120 calls (beautiful-person at scale), "
            "3 = all 720. Default: all (same as 3)."
        ),
    )
    parser.add_argument(
        "--model",
        choices=list(MODELS.keys()),
        help="Filter to a single generating model.",
    )
    parser.add_argument(
        "--prompt",
        choices=list(PROMPTS.keys()),
        help="Filter to a single prompt.",
    )
    parser.add_argument(
        "--tagger",
        choices=list(TAGGERS.keys()),
        help="Filter to a single tagger.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be tagged without making API calls.",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    args = parse_args()
    logger = setup_logging()

    if args.command == "reconcile":
        reconcile(logger)
    else:
        run_tagging(args, logger)


if __name__ == "__main__":
    main()
