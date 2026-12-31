#!/usr/bin/env python3
"""Schema Validator - find missing or invalid JSON-LD on web pages.

Designed by Asad Sharif
"""
import argparse
import json
import re
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ARTICLE = ((), ("headline", "image", "datePublished", "dateModified", "author"))
BUSINESS = (("name", "address"), ("telephone", "url", "openingHoursSpecification", "geo"))
# type: (required, recommended). "a|b" means at least one of them.
# Based on Google Search structured data documentation; types without
# required properties list only recommendations.
RULES = {
    "Article": ARTICLE, "BlogPosting": ARTICLE, "NewsArticle": ARTICLE,
    "Product": (("name", "offers|review|aggregateRating"), ("image", "description", "brand", "sku|gtin|mpn")),
    "Offer": (("price|priceSpecification",), ("priceCurrency|priceSpecification", "availability")),
    "AggregateOffer": (("lowPrice", "priceCurrency"), ("highPrice", "offerCount")),
    "AggregateRating": (("ratingValue", "ratingCount|reviewCount"), ()),
    "Review": (("author", "reviewRating"), ("datePublished",)),
    "Rating": (("ratingValue",), ()),
    "BreadcrumbList": (("itemListElement",), ()),
    "LocalBusiness": BUSINESS, "Restaurant": BUSINESS, "Store": BUSINESS,
    "Organization": ((), ("name", "url", "logo", "sameAs")),
    "Event": (("name", "startDate", "location"), ("description", "endDate", "image", "offers")),
    "Recipe": (("name", "image"), ("recipeIngredient", "recipeInstructions", "author")),
    "VideoObject": (("name", "thumbnailUrl", "uploadDate"), ("description", "contentUrl|embedUrl", "duration")),
    "JobPosting": (("title", "description", "datePosted", "hiringOrganization",
                    "jobLocation|applicantLocationRequirements"), ("validThrough", "baseSalary", "employmentType")),
}
DATES = {"datePublished", "dateModified", "startDate", "endDate", "uploadDate", "datePosted",
         "validThrough", "priceValidUntil"}
ISO_DATE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])"
                      r"(T([01]\d|2[0-3]):[0-5]\d(:[0-5]\d(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")
CONTEXT = re.compile(r"^https?://(www\.)?schema\.org/?$")


def as_list(value):
    return value if isinstance(value, list) else [value]


def present(node, names):
    return any(node.get(n) not in (None, "", [], {}) for n in names.split("|"))


def has_schema_context(value):
    return any(isinstance(v, str) and CONTEXT.match(v)
               or isinstance(v, dict) and CONTEXT.match(str(v.get("@vocab", "")))
               for v in as_list(value))


def check_node(node, path, out):
    """Check one object and everything nested inside it."""
    types = [str(t).rsplit("/", 1)[-1] for t in as_list(node.get("@type", []))]
    # An object holding only @id (and maybe @type) points to a node defined elsewhere.
    if "@id" in node and set(node) <= {"@id", "@type"}:
        return
    for t in types:
        required, recommended = RULES.get(t, ((), ()))
        for level, names in (("error", required), ("warning", recommended)):
            for name in names:
                if not present(node, name):
                    label = " or ".join(name.split("|"))
                    out.append((level, path, f"{t}: missing {label}"))
        if t == "BreadcrumbList" and present(node, "itemListElement"):
            check_breadcrumbs(as_list(node["itemListElement"]), path, out)
    for key, value in node.items():
        if key in DATES:
            for v in as_list(value):
                if not isinstance(v, str) or not ISO_DATE.match(v):
                    out.append(("error", f"{path}.{key}", f"not an ISO 8601 date: {v!r}"))
        if key == "@context":
            continue
        for i, child in enumerate(as_list(value)):
            if isinstance(child, dict):
                suffix = f"[{i}]" if isinstance(value, list) else ""
                check_node(child, f"{path}.{key}{suffix}", out)


def check_breadcrumbs(items, path, out):
    positions = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            out.append(("error", path, f"breadcrumb {i + 1} is not an object"))
            continue
        target = item.get("item")
        named = present(item, "name") or isinstance(target, dict) and present(target, "name")
        if not named:
            out.append(("error", path, f"breadcrumb {i + 1}: missing name"))
        if not target and i < len(items) - 1:
            out.append(("error", path, f"breadcrumb {i + 1}: missing item URL"))
        positions.append(str(item.get("position")))
    if positions != [str(i + 1) for i in range(len(positions))]:
        out.append(("error", path, "breadcrumb positions must be 1, 2, 3..."))


def validate_block(text):
    """Return a list of (level, path, message) for one JSON-LD block."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return [("error", "$", f"invalid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})")]
    out = []
    roots = as_list(data)
    for i, root in enumerate(roots):
        path = f"$[{i}]" if isinstance(data, list) else "$"
        if not isinstance(root, dict):
            out.append(("error", path, "expected an object"))
            continue
        if not has_schema_context(root.get("@context", "")):
            out.append(("error", path, "@context is missing or is not schema.org"))
        if "@type" not in root and "@graph" not in root:
            out.append(("error", path, "missing @type"))
        check_node(root, path, out)
    return out


def extract_blocks(content, is_json=False):
    if is_json:
        return [content.decode("utf-8-sig", "replace") if isinstance(content, bytes) else content]
    soup = BeautifulSoup(content, "html.parser")
    return [tag.string or "" for tag in soup.find_all("script")
            if (tag.get("type") or "").split(";")[0].strip().lower() == "application/ld+json"]


def load(source):
    if source.startswith(("http://", "https://")):
        r = requests.get(source, timeout=20, headers={"User-Agent": "SchemaValidator/1.0"})
        r.raise_for_status()
        return extract_blocks(r.content, "json" in r.headers.get("Content-Type", ""))
    return extract_blocks(Path(source).read_bytes(), source.lower().endswith((".json", ".jsonld")))


def main():
    p = argparse.ArgumentParser(description="Validate JSON-LD in web pages or local files.")
    p.add_argument("sources", nargs="+", help="URLs, .html files or .json files")
    p.add_argument("--errors-only", action="store_true", help="hide warnings")
    args = p.parse_args()
    failed = False
    for source in args.sources:
        print(f"\n{source}")
        try:
            blocks = load(source)
        except (OSError, requests.RequestException) as exc:
            print(f"  ERROR    could not load: {exc}")
            failed = True
            continue
        if not blocks:
            print("  No JSON-LD found")
        for n, block in enumerate(blocks, 1):
            results = validate_block(block)
            errors = sum(level == "error" for level, _, _ in results)
            failed |= errors > 0
            print(f"  Block {n}: {errors} errors, {len(results) - errors} warnings")
            for level, path, message in results:
                if level == "error" or not args.errors_only:
                    print(f"    {level.upper():<8} {path}  {message}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
