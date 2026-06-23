from __future__ import annotations

KEYWORDS = {
    "news": "possible_news_list",
    "notice": "possible_notice_list",
    "announcement": "possible_notice_list",
    "press": "possible_news_list",
    "standard": "possible_standards",
    "publication": "possible_publications",
    "regulation": "possible_regulations",
    "banner": "banner_or_carousel",
    "carousel": "banner_or_carousel",
    "slider": "banner_or_carousel",
    "quick": "quick_links",
}

SEMANTIC_TAGS = {"header", "nav", "main", "section", "article", "aside", "footer"}
ROLE_LABELS = {
    "banner": "header_or_navigation",
    "navigation": "header_or_navigation",
    "main": "main_content",
    "complementary": "side_content",
}


def detect_blocks(dom: dict) -> dict:
    elements = dom.get("elements", [])
    doc = dom.get("document") or {}
    doc_height = max(float(doc.get("height") or 1), 1)
    candidates = []
    for el in elements:
        bbox = el.get("bbox") or {}
        width = float(bbox.get("width") or 0)
        height = float(bbox.get("height") or 0)
        if width < 120 or height < 45:
            continue
        if height > doc_height * 0.82 and len(elements) > 4:
            continue
        score = monitorability_score(el)
        semantic = el.get("tag") in SEMANTIC_TAGS or el.get("role") in ROLE_LABELS or keyword_label(el) is not None
        if not semantic and score < 0.22:
            continue
        candidates.append({**el, "score": score})

    candidates.sort(key=lambda e: candidate_rank(e), reverse=True)
    selected = []
    for el in candidates:
        if any(overlap_ratio(el["bbox"], kept["bbox"]) > 0.72 for kept in selected):
            continue
        selected.append(el)
        if len(selected) >= 24:
            break

    selected.sort(key=lambda e: (e["bbox"]["y"], e["bbox"]["x"]))
    blocks = []
    for index, el in enumerate(selected, start=1):
        blocks.append(
            {
                "block_key": f"B{index:02d}",
                "bbox": round_bbox(el["bbox"]),
                "auto_label": auto_label(el),
                "dom_candidates": [el.get("selector")],
                "monitorability_score": round(float(el.get("score") or 0), 3),
                "confidence": round(min(0.95, 0.45 + float(el.get("score") or 0)), 3),
                "sample_text": (el.get("text") or "")[:160],
                "link_count": el.get("linkCount") or 0,
            }
        )
    return {
        "source_url": dom.get("url"),
        "title": dom.get("title"),
        "viewport": dom.get("viewport"),
        "document": dom.get("document"),
        "blocks": blocks,
    }


def monitorability_score(el: dict) -> float:
    text_len = min(int(el.get("textLength") or 0), 1500) / 1500
    links = min(int(el.get("linkCount") or 0), 20) / 20
    children = min(int(el.get("childCount") or 0), 30) / 30
    tag_bonus = 0.25 if el.get("tag") in SEMANTIC_TAGS else 0
    role_bonus = 0.18 if el.get("role") else 0
    keyword_bonus = 0.25 if keyword_label(el) else 0
    return min(1.0, text_len * 0.25 + links * 0.35 + children * 0.12 + tag_bonus + role_bonus + keyword_bonus)


def candidate_rank(el: dict) -> tuple:
    bbox = el.get("bbox") or {}
    area = float(bbox.get("width") or 0) * float(bbox.get("height") or 0)
    return (float(el.get("score") or 0), -area)


def keyword_label(el: dict) -> str | None:
    haystack = " ".join(str(el.get(k) or "").lower() for k in ("id", "className", "role", "selector", "text"))
    for keyword, label in KEYWORDS.items():
        if keyword in haystack:
            return label
    return None


def auto_label(el: dict) -> str:
    if el.get("role") in ROLE_LABELS:
        return ROLE_LABELS[el["role"]]
    if el.get("tag") in {"header", "nav"}:
        return "header_or_navigation"
    if el.get("tag") == "footer":
        return "footer"
    label = keyword_label(el)
    if label:
        return label
    if int(el.get("linkCount") or 0) >= 4:
        return "link_list_or_content_block"
    return "content_block"


def overlap_ratio(a: dict, b: dict) -> float:
    ax1, ay1 = float(a["x"]), float(a["y"])
    ax2, ay2 = ax1 + float(a["width"]), ay1 + float(a["height"])
    bx1, by1 = float(b["x"]), float(b["y"])
    bx2, by2 = bx1 + float(b["width"]), by1 + float(b["height"])
    ix = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    if inter <= 0:
        return 0.0
    area_a = max(1.0, float(a["width"]) * float(a["height"]))
    area_b = max(1.0, float(b["width"]) * float(b["height"]))
    return inter / min(area_a, area_b)


def round_bbox(bbox: dict) -> dict:
    return {key: round(float(bbox.get(key) or 0), 2) for key in ("x", "y", "width", "height")}
