# NSFW detector for discord/websites

Ready to use as serverless on runpod

request:
```
{
  "images": [
    {
      "id": "img_1",
      "url": "https://..."
    },
    {
      "id": "img_2",
      "base64": "..."
    }
  ],
  "threshold_nsfw": 0.80,
  "batch_size": 8,
  "return_topk": 2
}
```

response:
```
{
  "model": "theusamaaslam/vit-Large-nsfw-detector",
  "version": "2026-03",
  "results": [
    {
      "id": "img_1",
      "label": "safe",
      "scores": {
        "nsfw": 0.0312,
        "safe": 0.9688
      },
      "decision": "allow"
    },
    {
      "id": "img_2",
      "label": "nsfw",
      "scores": {
        "nsfw": 0.9231,
        "safe": 0.0769
      },
      "decision": "block"
    }
  ]
}
```