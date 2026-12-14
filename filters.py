"""টেলিগ্রাম ছাড়াই টেস্ট করা যায় এমন যাচাই ফাংশন।"""
import time
import unicodedata
import re
from collections import defaultdict, deque
from urllib.parse import urlparse

_hits = defaultdict(deque)


def normalize(text: str) -> str:
    # অদৃশ্য অক্ষর দিয়ে ফিল্টার ফাঁকি দেওয়া ঠেকায়
    text = re.sub("[\u200b-\u200d\ufeff]", "", text)
    return unicodedata.normalize("NFC", text).casefold()


def contains_word(text: str, words) -> bool:
    # বাংলা কার-চিহ্নে \b ঠিকমতো কাজ করে না, তাই নিজস্ব সীমানা
    edge = r"[\w\u0980-\u09FF]"
    text = normalize(text)
    return any(re.search(f"(?<!{edge}){re.escape(normalize(w))}(?!{edge})", text)
               for w in words)


def is_allowed_url(url: str, domains) -> bool:
    if "://" not in url:
        url = "http://" + url
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return any(host == d or host.endswith("." + d) for d in domains)


def is_flood(key, limit=5, seconds=10, now=None) -> bool:
    now = time.monotonic() if now is None else now
    q = _hits[key]
    q.append(now)
    while q and now - q[0] > seconds:
        q.popleft()
    return len(q) > limit
