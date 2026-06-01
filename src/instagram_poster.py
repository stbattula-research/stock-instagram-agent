"""
instagram_poster.py
Posts a multi-image carousel to Instagram Business/Creator using the Meta Graph API.

Required env vars:
  IG_USER_ID          – your Instagram Business Account numeric ID
  IG_ACCESS_TOKEN     – a long-lived Page/User access token (never expires if refreshed)
  IMAGE_HOST_URL      – a publicly accessible base URL where the slides are hosted
                        (GitHub Pages, Cloudflare R2 public bucket, etc.)
                        During testing, use Imgbb free API to upload images.
  IMGBB_API_KEY       – free API key from imgbb.com (1000 uploads/day)
"""

import os
import time
import requests
import base64
from datetime import datetime


GRAPH_BASE = "https://graph.facebook.com/v19.0"


# --------------------------------------------------------------------------- #
# Image hosting via Imgbb (free, 1000 uploads/day)
# --------------------------------------------------------------------------- #
def upload_to_imgbb(image_path: str) -> str:
    """
    Upload a local image to Imgbb and return its public URL.
    Sign up free at https://imgbb.com/
    """
    api_key = os.environ.get("IMGBB_API_KEY")
    if not api_key:
        raise EnvironmentError("IMGBB_API_KEY not set.")

    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")

    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={"key": api_key, "image": b64},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    url = data["data"]["url"]
    print(f"[imgbb] Uploaded → {url}")
    return url


# --------------------------------------------------------------------------- #
# Meta Graph API helpers
# --------------------------------------------------------------------------- #
def _create_image_container(image_url: str, is_carousel_item: bool = True) -> str:
    """
    Step 1: Create a media container for one image.
    Returns the container ID.
    """
    user_id = os.environ["IG_USER_ID"]
    token   = os.environ["IG_ACCESS_TOKEN"]

    params = {
        "image_url": image_url,
        "access_token": token,
    }
    if is_carousel_item:
        params["is_carousel_item"] = "true"

    resp = requests.post(
        f"{GRAPH_BASE}/{user_id}/media",
        params=params,
        timeout=30,
    )
    resp.raise_for_status()
    container_id = resp.json()["id"]
    print(f"[ig] Image container created: {container_id}")
    return container_id


def _create_carousel_container(item_ids: list[str], caption: str) -> str:
    """
    Step 2: Create the carousel container referencing all image containers.
    Returns the carousel container ID.
    """
    user_id = os.environ["IG_USER_ID"]
    token   = os.environ["IG_ACCESS_TOKEN"]

    resp = requests.post(
        f"{GRAPH_BASE}/{user_id}/media",
        params={
            "media_type": "CAROUSEL",
            "children": ",".join(item_ids),
            "caption": caption,
            "access_token": token,
        },
        timeout=30,
    )
    resp.raise_for_status()
    carousel_id = resp.json()["id"]
    print(f"[ig] Carousel container created: {carousel_id}")
    return carousel_id


def _publish_container(container_id: str) -> str:
    """
    Step 3: Publish the carousel container.
    Returns the published media ID.
    """
    user_id = os.environ["IG_USER_ID"]
    token   = os.environ["IG_ACCESS_TOKEN"]

    resp = requests.post(
        f"{GRAPH_BASE}/{user_id}/media_publish",
        params={
            "creation_id": container_id,
            "access_token": token,
        },
        timeout=30,
    )
    resp.raise_for_status()
    media_id = resp.json()["id"]
    print(f"[ig] Published! Media ID: {media_id}")
    return media_id


def _check_container_status(container_id: str) -> str:
    """Poll until the container is ready (status = FINISHED)."""
    token = os.environ["IG_ACCESS_TOKEN"]
    for attempt in range(12):
        resp = requests.get(
            f"{GRAPH_BASE}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=15,
        )
        status = resp.json().get("status_code", "UNKNOWN")
        print(f"[ig] Container {container_id} status: {status} (attempt {attempt + 1})")
        if status == "FINISHED":
            return status
        if status == "ERROR":
            raise RuntimeError(f"Instagram container {container_id} entered ERROR state.")
        time.sleep(5)
    raise TimeoutError(f"Container {container_id} never reached FINISHED state.")


# --------------------------------------------------------------------------- #
# Main posting function
# --------------------------------------------------------------------------- #
def post_carousel(slide_paths: list[str], analysis: dict) -> str:
    """
    Full end-to-end: upload images → create containers → publish carousel.
    Returns the published media ID.
    """
    caption = (
        f"{analysis['instagram_caption']}\n\n"
        f"📊 {analysis['ticker']} | {analysis['signal']} | "
        f"Target: ${analysis['target_price']:.2f}\n\n"
        f"{analysis['hashtags']}\n\n"
        f"⚠️ {analysis['disclaimer']}"
    )

    print("\n[ig] Step 1: Uploading slides to Imgbb …")
    public_urls = []
    for path in slide_paths:
        url = upload_to_imgbb(path)
        public_urls.append(url)
        time.sleep(1)  # be gentle to the free API

    print("\n[ig] Step 2: Creating image containers …")
    item_ids = []
    for url in public_urls:
        cid = _create_image_container(url, is_carousel_item=True)
        _check_container_status(cid)
        item_ids.append(cid)
        time.sleep(2)

    print("\n[ig] Step 3: Creating carousel container …")
    carousel_id = _create_carousel_container(item_ids, caption)
    _check_container_status(carousel_id)

    print("\n[ig] Step 4: Publishing …")
    media_id = _publish_container(carousel_id)

    print(f"\n✅ Posted successfully! Media ID: {media_id}")
    return media_id


if __name__ == "__main__":
    # Smoke test — won't actually post without valid credentials
    print("instagram_poster.py loaded OK")
    print("Required env vars: IG_USER_ID, IG_ACCESS_TOKEN, IMGBB_API_KEY")
