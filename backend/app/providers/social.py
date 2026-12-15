"""Local research adapters. Only minimized records leave normalization."""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.providers.apify import Client

SOURCES = {
    "apify_instagram": ("ig_posts", "ig_reels", "ig_details"),
    "apify_tiktok": ("tiktok",),
    "apify_reddit": ("reddit",),
}
ACTORS = {
    "ig_posts": "apify~instagram-hashtag-scraper",
    "ig_reels": "apify~instagram-reel-scraper",
    "ig_details": "apify~instagram-scraper",
    "tiktok": "clockworks~tiktok-scraper",
    "reddit": "trudax~reddit-scraper-lite",
}
METRICS = {
    "ig_posts": {
        "instagram_posts_count": "",
        "instagram_likes_sum": "likesCount",
        "instagram_comments_sum": "commentsCount",
    },
    "ig_reels": {"instagram_reel_plays_sum": "videoPlayCount"},
    "ig_details": {"instagram_hashtag_posts_total": "postsCount"},
    "tiktok": {
        "tiktok_videos_count": "",
        "tiktok_plays_sum": "playCount",
        "tiktok_likes_sum": "diggCount",
        "tiktok_shares_sum": "shareCount",
        "tiktok_saves_sum": "collectCount",
        "tiktok_comments_sum": "commentCount",
    },
    "reddit": {
        "reddit_posts_count": "",
        "reddit_comments_sum": "numberOfComments",
        "reddit_upvotes_sum": "upVotes",
    },
}
VIDEO = {"instagram_reel_plays_sum", "tiktok_videos_count", "tiktok_plays_sum"}
Item = dict[str, Any]


def inputs(kind: str, term: str, n: int) -> Item:
    if kind == "ig_posts":
        return {"hashtags": [term], "resultsType": "posts", "resultsLimit": n}
    if kind == "ig_reels":
        if term not in ("ysl", "dior"):
            raise ValueError("Invalid brand profile")
        return {"username": [term], "resultsLimit": n}
    if kind == "ig_details":
        return {
            "directUrls": [f"https://www.instagram.com/explore/tags/{term}/"],
            "resultsType": "details",
            "resultsLimit": n,
        }
    if kind == "tiktok":
        return {"searchQueries": [term], "searchSection": "/video", "resultsPerPage": n}
    if kind == "reddit":
        return {
            "searches": [term],
            "searchPosts": True,
            "searchComments": False,
            "searchCommunities": False,
            "searchUsers": False,
            "skipComments": True,
            "includeMediaLinks": True,
            "sort": "new",
            "maxItems": n,
        }
    raise ValueError("Unknown Actor")


def excerpt(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    sensitive = re.compile(
        r"[@\uff20]|://|www\.|(?:[\w-]+\.)+[a-z]{2,}\b|(?<!\w)/?u/",
        re.IGNORECASE,
    )
    return (
        " ".join(word for word in value.split() if not sensitive.search(word))[:280]
        or None
    )


def minimize(kind: str, item: Item) -> Item | None:
    if kind == "tiktok" and (item.get("isAd") or item.get("isSponsored")):
        return None
    if kind == "reddit" and item.get("dataType") != "post":
        return None
    fields = METRICS[kind].values()
    counts: Item = {}
    for field in fields:
        value = item.get(field)
        if (
            field
            and type(value) is int
            and value >= 0
            and (field != "postsCount" or value)
        ):
            counts[field] = value
    if kind == "ig_details":
        return {"raw_metadata_json": counts}
    key = item.get("id")
    if type(key) not in (int, str) or not re.fullmatch(
        "[A-Za-z0-9_-]{1,128}", str(key)
    ):
        raise ValueError("Invalid post ID")
    url = title = None
    if kind == "reddit":
        counts["dataType"] = "post"
        title = excerpt(item.get("title"))
        url = f"https://www.reddit.com/comments/{key}/"
        stamp = "createdAt"
        body = "body"
    elif kind == "tiktok":
        stamp = "createTimeISO"
        body = "text"
    else:
        code = item.get("shortCode")
        if isinstance(code, str) and re.fullmatch("[A-Za-z0-9_-]{1,128}", code):
            url = f"https://www.instagram.com/p/{code}/"
        stamp = "timestamp"
        body = "caption"
    published = datetime.fromisoformat(item[stamp]) if item.get(stamp) else None
    if published and not published.tzinfo:
        raise ValueError("Missing timezone")
    return {
        "external_id": str(key),
        "canonical_url": url,
        "title": title,
        "text_excerpt": excerpt(item.get(body)),
        "published_at": published,
        "raw_metadata_json": counts,
    }


@dataclass
class Snapshot:
    records: list[Item]
    metrics: list[Item]


class Social:
    capabilities: tuple[str, ...] = ("snapshot",)

    def __init__(self, client: Client):
        self.client = client
        self.kind = client.kind

    def health_check(self) -> str:
        return self.client.health_check()

    def collect(self, terms: list[str], backfill: bool) -> list[Item]:
        _, items, _ = self.client.run_items(
            ACTORS[self.kind],
            inputs(self.kind, terms[0], self.client.options.limit(self.kind)),
        )
        return items

    def validate(self, batch: list[Item]) -> None:
        if self.kind == "ig_details" and len(batch) > 1:
            raise ValueError("Ambiguous hashtag total")

    def normalize(self, batch: list[Item]) -> Snapshot:
        self.validate(batch)
        records: dict[str, Item] = {}
        for item in batch:
            record = minimize(self.kind, item)
            if record is not None:
                records.setdefault(record.get("external_id", ""), record)
        size = len(records)
        metrics = []
        for name, field in METRICS[self.kind].items():
            visible = [
                value
                for row in records.values()
                if (value := row["raw_metadata_json"].get(field) if field else 1)
                is not None
            ]
            metrics.append(
                {
                    "metric_name": name,
                    "metric_value": sum(visible) if visible else None,
                    "quality_status": "unknown"
                    if not visible
                    else "partial"
                    if len(visible) < size
                    else "measured",
                    "signal_family": "video_attention"
                    if name in VIDEO
                    else "social_discussion",
                    "value_nature": "raw" if self.kind == "ig_details" else "sampled",
                    "metadata_json": {
                        "sample_size": size,
                        "components_total": size,
                        "components_present": len(visible),
                    },
                }
            )
        return Snapshot(
            [] if self.kind == "ig_details" else list(records.values()), metrics
        )
