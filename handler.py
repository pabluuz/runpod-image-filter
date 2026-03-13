import base64
import io
import math
import requests
from PIL import Image
import torch
import runpod

from model import get_model, MODEL_ID

SESSION = requests.Session()
TIMEOUT = 10

def load_image(item: dict) -> Image.Image:
    if "base64" in item:
        raw = base64.b64decode(item["base64"])
        return Image.open(io.BytesIO(raw)).convert("RGB")

    if "url" in item:
        resp = SESSION.get(item["url"], timeout=TIMEOUT)
        resp.raise_for_status()
        return Image.open(io.BytesIO(resp.content)).convert("RGB")

    raise ValueError("Each image item must contain either 'url' or 'base64'.")

def chunked(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]

def classify_batch(images):
    processor, model, device = get_model()

    inputs = processor(images=images, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.softmax(outputs.logits, dim=-1).cpu().tolist()

    id2label = model.config.id2label
    results = []

    for p in probs:
        row = {id2label[i].lower(): float(score) for i, score in enumerate(p)}
        label_idx = max(range(len(p)), key=lambda i: p[i])
        label = id2label[label_idx].lower()
        results.append({
            "label": label,
            "scores": row
        })

    return results

def decide(nsfw_score: float, threshold_nsfw: float, threshold_review: float):
    if nsfw_score >= threshold_nsfw:
        return "block"
    if nsfw_score >= threshold_review:
        return "review"
    return "allow"

def handler(job):
    payload = job["input"]

    image_items = payload.get("images", [])
    if not image_items:
        return {"error": "Missing 'images' array."}

    threshold_nsfw = float(payload.get("threshold_nsfw", 0.80))
    threshold_review = float(payload.get("threshold_review", 0.50))
    batch_size = int(payload.get("batch_size", 8))

    if batch_size < 1 or batch_size > 32:
        return {"error": "batch_size must be between 1 and 32."}

    loaded = []
    ids = []

    for idx, item in enumerate(image_items):
        image_id = item.get("id", f"img_{idx}")
        img = load_image(item)
        ids.append(image_id)
        loaded.append(img)

    final_results = []
    total = len(loaded)
    processed = 0

    for images_chunk, ids_chunk in zip(chunked(loaded, batch_size), chunked(ids, batch_size)):
        batch_results = classify_batch(images_chunk)

        for image_id, result in zip(ids_chunk, batch_results):
            nsfw_score = float(result["scores"].get("nsfw", 0.0))
            result["id"] = image_id
            result["decision"] = decide(
                nsfw_score=nsfw_score,
                threshold_nsfw=threshold_nsfw,
                threshold_review=threshold_review
            )
            final_results.append(result)

        processed += len(images_chunk)
        runpod.serverless.progress_update(job, f"{processed}/{total} images processed")

    return {
        "model": MODEL_ID,
        "count": len(final_results),
        "results": final_results
    }

runpod.serverless.start({"handler": handler})