#!/usr/bin/env python3
import argparse
import base64
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from openai import OpenAI


def load_prompts(input_path: Path) -> list[str]:
    if input_path.suffix.lower() == ".csv":
        with input_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if "prompt" not in reader.fieldnames:
                raise ValueError("CSV must include a 'prompt' column")
            return [row["prompt"].strip() for row in reader if row.get("prompt")]
    with input_path.open(encoding="utf-8") as handle:
        return [line.strip() for line in handle if line.strip()]


def write_image(output_dir: Path, prompt: str, image_b64: str, index: int) -> Path:
    safe_stub = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in prompt)[:50]
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    filename = f"{timestamp}_{index:04d}_{safe_stub}.png"
    output_path = output_dir / filename
    output_path.write_bytes(base64.b64decode(image_b64))
    return output_path


def generate_image(
    client: "OpenAI", prompt: str, model: str, size: str, quality: str
) -> dict:
    return client.images.generate(
        model=model,
        prompt=prompt,
        size=size,
        quality=quality,
        n=1,
        response_format="b64_json",
    )


def run_batch(
    prompts: list[str],
    output_dir: Path,
    model: str,
    size: str,
    quality: str,
    max_workers: int,
    max_retries: int,
    retry_delay: float,
) -> list[dict]:
    try:
        from openai import OpenAI
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Missing dependency 'openai'. Install with: pip install -r requirements.txt"
        ) from exc

    client = OpenAI()
    results: list[dict] = []

    def task(prompt: str, index: int) -> dict:
        attempts = 0
        while True:
            try:
                response = generate_image(client, prompt, model, size, quality)
                image_data = response.data[0].b64_json
                image_path = write_image(output_dir, prompt, image_data, index)
                return {
                    "prompt": prompt,
                    "image_path": str(image_path),
                    "model": model,
                    "size": size,
                    "quality": quality,
                    "status": "success",
                }
            except Exception as exc:
                attempts += 1
                if attempts > max_retries:
                    return {
                        "prompt": prompt,
                        "error": str(exc),
                        "model": model,
                        "size": size,
                        "quality": quality,
                        "status": "failed",
                    }
                time.sleep(retry_delay)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(task, prompt, index): prompt
            for index, prompt in enumerate(prompts, start=1)
        }
        for future in as_completed(futures):
            results.append(future.result())
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate images in bulk using the OpenAI Images API."
    )
    parser.add_argument("input", type=Path, help="CSV or TXT file containing prompts")
    parser.add_argument("output", type=Path, help="Directory for generated images")
    parser.add_argument("--model", default="gpt-image-1", help="Image model to use")
    parser.add_argument("--size", default="1024x1024", help="Image size")
    parser.add_argument("--quality", default="standard", help="Image quality")
    parser.add_argument("--max-workers", type=int, default=4, help="Parallel workers")
    parser.add_argument("--max-retries", type=int, default=3, help="Retry attempts")
    parser.add_argument("--retry-delay", type=float, default=2.0, help="Retry delay")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 1

    args.output.mkdir(parents=True, exist_ok=True)

    prompts = load_prompts(args.input)
    if not prompts:
        print("No prompts found in input file.", file=sys.stderr)
        return 1

    results = run_batch(
        prompts,
        args.output,
        args.model,
        args.size,
        args.quality,
        args.max_workers,
        args.max_retries,
        args.retry_delay,
    )

    manifest_path = args.output / "manifest.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)

    success_count = sum(1 for item in results if item["status"] == "success")
    failure_count = len(results) - success_count
    print(f"Generated {success_count} images. Failed: {failure_count}")
    print(f"Manifest saved to {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
