"""
images.py — FREE image generation (optional).

Uses Pollinations.ai, which is genuinely free and needs NO API key and NO signup
for basic use. We just build a URL from the prompt; opening it returns an image.

This is optional. By default the system gives you IMAGE PROMPTS (text) so you can
paste them into any free tool. If you want the tool to actually download images,
call download_image().
"""

import os
import urllib.parse
import urllib.request
from datetime import datetime

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "images")


def image_url(prompt, width=1024, height=1024):
    """Return a free Pollinations image URL for a given prompt. No key needed."""
    encoded = urllib.parse.quote(prompt)
    return (f"https://image.pollinations.ai/prompt/{encoded}"
            f"?width={width}&height={height}&nologo=true")


def download_image(prompt, post_code="img", width=1024, height=1024, timeout=90):
    """Download the generated image to /output/images and return the file path."""
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    url = image_url(prompt, width, height)
    ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = os.path.join(_OUTPUT_DIR, f"{post_code}_{ts}.jpg")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(path, "wb") as f:
        f.write(resp.read())
    return path
