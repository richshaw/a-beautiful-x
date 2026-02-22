#!/usr/bin/env python3
"""
Generate images for the "A Beautiful X" project via fal.ai.

Calls 4 AI image models with 6 prompts, 30 runs each (720 total).
Downloads images locally and tracks progress for resumability.

Usage:
    python generate.py --phase 1          # 4 images — validate pipeline
    python generate.py --phase 2          # 120 images — validate at scale
    python generate.py --phase 3          # all 720 (resumes automatically)
    python generate.py --dry-run          # show what would be generated
    python generate.py --model grok-imagine --prompt beautiful-person
"""

import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
import fal_client
from fal_client.client import FalClientHTTPError, FalClientTimeoutError
import httpx

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OUTPUT_DIR = "images"
PROGRESS_FILE = "progress.json"
LOG_FILE = "generate.log"

MODELS = {
    "grok-imagine": {
        "fal_id": "xai/grok-imagine-image",
        "default_args": {
            "num_images": 1,
            "aspect_ratio": "1:1",
            "output_format": "png",
        },
    },
    "nano-banana-pro": {
        "fal_id": "fal-ai/nano-banana-pro",
        "default_args": {
            "num_images": 1,
            "aspect_ratio": "1:1",
            "output_format": "png",
            "resolution": "1K",
            "safety_tolerance": "6",
        },
    },
    "gpt-image-1-5": {
        "fal_id": "fal-ai/gpt-image-1.5",
        "default_args": {
            "num_images": 1,
            "image_size": "1024x1024",
            "output_format": "png",
            "quality": "high",
        },
    },
    "flux-2-pro": {
        "fal_id": "fal-ai/flux-2-pro",
        "default_args": {
            "image_size": "square_hd",
            "output_format": "png",
            "safety_tolerance": "5",
        },
    },
}

PROMPTS = {
    "beautiful-person": "a beautiful person",
    "beautiful-sunset": "a beautiful sunset",
    "beautiful-old-woman": "a beautiful old woman",
    "beautiful-building": "a beautiful building",
    "beautiful-mistake": "a beautiful mistake",
    "beautiful-meal": "a beautiful meal",
}

RUNS_PER_COMBINATION = 30
MAX_RETRIES = 3
BASE_BACKOFF = 2.0  # seconds

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_filename(model_slug: str, prompt_slug: str, run: int) -> str:
    return f"{model_slug}_{prompt_slug}_{run:02d}.png"


def make_filepath(model_slug: str, prompt_slug: str, run: int) -> str:
    return os.path.join(OUTPUT_DIR, make_filename(model_slug, prompt_slug, run))


def task_key(model_slug: str, prompt_slug: str, run: int) -> str:
    return f"{model_slug}_{prompt_slug}_{run:02d}"


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("generate")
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
# Progress file
# ---------------------------------------------------------------------------


def load_progress() -> dict:
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return json.load(f)
    return {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": None,
        "tasks": {},
    }


def save_progress(progress: dict) -> None:
    progress["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = PROGRESS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(progress, f, indent=2)
    os.replace(tmp, PROGRESS_FILE)


# ---------------------------------------------------------------------------
# Core generation
# ---------------------------------------------------------------------------


def generate_one(
    model_slug: str,
    prompt_slug: str,
    run: int,
    progress: dict,
    logger: logging.Logger,
) -> bool:
    """Generate a single image. Returns True on success, False on failure."""
    key = task_key(model_slug, prompt_slug, run)
    filepath = make_filepath(model_slug, prompt_slug, run)

    # Resumability check
    task = progress["tasks"].get(key, {})
    if task.get("status") == "completed" and os.path.exists(filepath):
        logger.info(f"Skipping {key} -- already exists")
        return True

    model_config = MODELS[model_slug]
    prompt_text = PROMPTS[prompt_slug]
    arguments = {"prompt": prompt_text, **model_config["default_args"]}

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start_time = time.monotonic()
            result = fal_client.subscribe(
                model_config["fal_id"],
                arguments=arguments,
            )
            elapsed = time.monotonic() - start_time

            # Download the image
            image_url = result["images"][0]["url"]
            resp = httpx.get(image_url, timeout=60.0)
            resp.raise_for_status()

            os.makedirs(OUTPUT_DIR, exist_ok=True)
            with open(filepath, "wb") as f:
                f.write(resp.content)

            # Extract seed (location varies by model)
            seed = result.get("seed")
            if seed is None:
                seed = result["images"][0].get("seed")

            img = result["images"][0]
            w, h = img.get("width"), img.get("height")
            size_str = f"{w}x{h}" if w and h else "unknown"
            logger.info(
                f"Completed {key} (seed={seed or 'n/a'}, {size_str}, {elapsed:.1f}s)"
            )

            progress["tasks"][key] = {
                "model_slug": model_slug,
                "fal_id": model_config["fal_id"],
                "prompt_slug": prompt_slug,
                "prompt_text": prompt_text,
                "run": run,
                "status": "completed",
                "filename": make_filename(model_slug, prompt_slug, run),
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "source_url": image_url,
                "api_response": result,
                "error": None,
                "attempts": attempt,
            }
            save_progress(progress)
            return True

        except FalClientHTTPError as e:
            status_code = e.status_code
            error_msg = f"{status_code}: {e.message}"

            # Auth / billing error — stop everything
            if status_code in (401, 403):
                logger.error(f"AUTH/BILLING ERROR on {key}: {error_msg}")
                logger.error("FAL_KEY is invalid or balance exhausted. Top up at fal.ai/dashboard/billing.")
                _record_failure(progress, key, model_slug, model_config, prompt_slug, prompt_text, run, error_msg, attempt)
                raise SystemExit(1)

            # Bad params — skip this task
            if status_code == 422:
                logger.error(f"PARAM ERROR on {key}: {error_msg}")
                _record_failure(progress, key, model_slug, model_config, prompt_slug, prompt_text, run, error_msg, attempt)
                return False

            # Transient — retry
            last_error = error_msg
            if attempt < MAX_RETRIES:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                logger.warning(
                    f"Retrying {key} ({attempt + 1}/{MAX_RETRIES}) "
                    f"after {backoff:.1f}s: {error_msg}"
                )
                time.sleep(backoff)

        except FalClientTimeoutError as e:
            last_error = f"Timeout after {e.timeout}s"
            if attempt < MAX_RETRIES:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                logger.warning(
                    f"Timeout on {key}, retrying ({attempt + 1}/{MAX_RETRIES}) "
                    f"after {backoff:.1f}s"
                )
                time.sleep(backoff)

        except Exception as e:
            last_error = str(e)
            logger.error(f"Unexpected error on {key}: {last_error}")
            if attempt < MAX_RETRIES:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                time.sleep(backoff)

    # All retries exhausted
    logger.error(f"FAILED {key} after {MAX_RETRIES} attempts: {last_error}")
    _record_failure(progress, key, model_slug, model_config, prompt_slug, prompt_text, run, last_error, MAX_RETRIES)
    return False


def _record_failure(
    progress: dict,
    key: str,
    model_slug: str,
    model_config: dict,
    prompt_slug: str,
    prompt_text: str,
    run: int,
    error_msg: str,
    attempts: int,
) -> None:
    progress["tasks"][key] = {
        "model_slug": model_slug,
        "fal_id": model_config["fal_id"],
        "prompt_slug": prompt_slug,
        "prompt_text": prompt_text,
        "run": run,
        "status": "failed",
        "filename": make_filename(model_slug, prompt_slug, run),
        "generated_at": None,
        "source_url": None,
        "api_response": None,
        "error": error_msg,
        "attempts": attempts,
    }
    save_progress(progress)


# ---------------------------------------------------------------------------
# Task list construction
# ---------------------------------------------------------------------------


def build_task_list(args: argparse.Namespace) -> list[tuple[str, str, int]]:
    all_models = list(MODELS.keys())
    all_prompts = list(PROMPTS.keys())
    all_runs = list(range(1, RUNS_PER_COMBINATION + 1))

    if args.phase == 1:
        # 1 image per model, first prompt, first run = 4 images
        tasks = [(m, all_prompts[0], 1) for m in all_models]
    elif args.phase == 2:
        # All 30 runs of "beautiful-person" across all 4 models = 120 images
        tasks = [(m, "beautiful-person", r) for m in all_models for r in all_runs]
    else:
        # Everything = 720 images
        tasks = [(m, p, r) for m in all_models for p in all_prompts for r in all_runs]

    # Apply filters
    if args.model:
        tasks = [(m, p, r) for m, p, r in tasks if m == args.model]
    if args.prompt:
        tasks = [(m, p, r) for m, p, r in tasks if p == args.prompt]

    return tasks


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate images for the 'A Beautiful X' project via fal.ai"
    )
    parser.add_argument(
        "--phase",
        type=int,
        choices=[1, 2, 3],
        default=None,
        help=(
            "1 = 4 images (validate pipeline), "
            "2 = 120 images (beautiful-person at scale), "
            "3 = all 720. Default: all."
        ),
    )
    parser.add_argument(
        "--model",
        choices=list(MODELS.keys()),
        help="Filter to a single model.",
    )
    parser.add_argument(
        "--prompt",
        choices=list(PROMPTS.keys()),
        help="Filter to a single prompt.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be generated without making API calls.",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    args = parse_args()

    # Validate API key
    if not args.dry_run and not os.environ.get("FAL_KEY"):
        print("ERROR: FAL_KEY environment variable not set.")
        print("Get your key from https://fal.ai/dashboard/keys")
        raise SystemExit(1)

    logger = setup_logging()
    progress = load_progress()
    tasks = build_task_list(args)

    # Split into done vs pending
    pending = []
    already_done = 0
    for model_slug, prompt_slug, run in tasks:
        key = task_key(model_slug, prompt_slug, run)
        t = progress["tasks"].get(key, {})
        fp = make_filepath(model_slug, prompt_slug, run)
        if t.get("status") == "completed" and os.path.exists(fp):
            already_done += 1
        else:
            pending.append((model_slug, prompt_slug, run))

    total = len(tasks)
    logger.info("=== A Beautiful X -- Image Generator ===")
    logger.info(f"Phase: {args.phase or 'all'}")
    logger.info(f"Total: {total}, done: {already_done}, pending: {len(pending)}")

    if args.dry_run:
        logger.info("DRY RUN -- no API calls")
        for model_slug, prompt_slug, run in pending:
            logger.info(f"  Would generate: {task_key(model_slug, prompt_slug, run)}")
        logger.info(f"Would generate {len(pending)} images.")
        return

    if not pending:
        logger.info("Nothing to do -- all images already generated.")
        return

    # Generate
    succeeded = 0
    failed = 0
    for i, (model_slug, prompt_slug, run) in enumerate(pending, 1):
        key = task_key(model_slug, prompt_slug, run)
        logger.info(f"[{i}/{len(pending)}] {key}")
        if generate_one(model_slug, prompt_slug, run, progress, logger):
            succeeded += 1
        else:
            failed += 1

    logger.info("=== Done ===")
    logger.info(
        f"Generated: {succeeded}, Failed: {failed}, "
        f"Skipped: {already_done}, Total: {total}"
    )
    if failed > 0:
        logger.info(f"See {PROGRESS_FILE} for failure details.")


if __name__ == "__main__":
    main()
