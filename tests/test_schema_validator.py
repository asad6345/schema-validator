import json
from pathlib import Path

from schema_validator import extract_blocks, validate_block

C = "https://schema.org"


def errors(data):
    text = data if isinstance(data, str) else json.dumps(data)
    return [m for level, _, m in validate_block(text) if level == "error"]


def test_example_page():
    html = (Path(__file__).parents[1] / "examples" / "product.html").read_bytes()
    found = errors(extract_blocks(html)[0])
    assert "Offer: missing price or priceSpecification" in found
    assert any("ISO 8601" in e for e in found)
    assert len(found) == 2


def test_valid_product():
    assert errors({"@context": C, "@type": "Product", "name": "x",
                   "offers": {"@type": "Offer", "price": 0, "priceCurrency": "USD"}}) == []


def test_invalid_json():
    assert errors('{"a": 1,}')[0].startswith("invalid JSON")


def test_context_and_type():
    assert len(errors({"name": "x"})) == 2
    assert errors({"@context": {"@vocab": C + "/"}, "@type": "Thing"}) == []


def test_graph_nodes_and_references():
    data = {"@context": C, "@graph": [{"@type": "Event", "name": "x"},
                                      {"@type": "LocalBusiness", "@id": "#b"}]}
    assert errors(data) == ["Event: missing startDate", "Event: missing location"]


def test_breadcrumbs():
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://example.com/"},
             {"@type": "ListItem", "position": 2, "name": "Page"}]
    data = {"@context": C, "@type": "BreadcrumbList", "itemListElement": items}
    assert errors(data) == []
    items[1]["position"] = 3
    assert errors(data) == ["breadcrumb positions must be 1, 2, 3..."]
