# Schema Validator

![tests](https://github.com/asad6345/schema-validator/actions/workflows/tests.yml/badge.svg)

Find missing and invalid JSON-LD structured data in live pages or local files.

## What it does

- Broken JSON, with the line and column
- Missing `@context` or `@type`
- Missing required and recommended properties, including nested objects and `@graph`
- Dates that are not ISO 8601
- Breadcrumb order, names and URLs

Property rules cover Article, Product, Offer, AggregateRating, Review, BreadcrumbList, LocalBusiness, Organization, Event, Recipe, VideoObject and JobPosting.

## Install

Requires Python 3.9 or later. Automatic tests run on 3.13 and 3.14.

```bash
git clone https://github.com/asad6345/schema-validator.git
cd schema-validator
pip install -r requirements.txt
```

## Usage

```bash
python schema_validator.py https://example.com/
python schema_validator.py examples/product.html
python schema_validator.py page1.html data.json --errors-only
```

## Good to know

- The exit code is 1 when errors are found, so it can run in a CI pipeline.
- Rules are based on Google's structured data documentation, which changes. Confirm important pages in the [Rich Results Test](https://search.google.com/test/rich-results).
- Types outside the list get only the general checks.
- JSON-LD added by JavaScript is not seen.

## Tests

```bash
pip install pytest
pytest
```

## Related tools

- [Log File Analyzer](https://github.com/asad6345/log-file-analyzer)
- [Internal Link Graph](https://github.com/asad6345/internal-link-graph)
- [Hreflang Checker](https://github.com/asad6345/hreflang-checker)
- [Redirect Mapper](https://github.com/asad6345/redirect-mapper)
- [GSC Insights](https://github.com/asad6345/gsc-insights)
- [Technical SEO Audit Tool](https://github.com/asad6345/technical-seo-audit-tool)

## Author

Designed by **Asad Sharif**, technical SEO specialist.
