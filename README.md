# Firecrawl Self-Hosted Review Benchmark

This repository contains the evidence package for a June 8, 2026 hands-on review of the open-source, self-hosted Firecrawl scraper API.

It includes the benchmark runner, raw endpoint responses, aggregate results, the review article draft, and generated illustrations used in the article.

## Scope

This was a self-hosted Firecrawl test, not a Firecrawl Cloud performance benchmark. The local Firecrawl API was tested at `http://localhost:3002` with no proxy, captcha-solving service, or OpenAI-compatible LLM key configured.

The test set used public documentation pages and scraping practice sites at low volume:

- `example.com`
- IANA example-domain documentation
- Firecrawl's public test site
- `quotes.toscrape.com`
- `books.toscrape.com`
- Firecrawl docs and `llms.txt`
- A W3C dummy PDF
- A controlled 404 URL on `example.com`

## Key Results

From run `20260608T064955Z`:

| Metric | Result |
|---|---:|
| Direct fetch reachability | 10/11 |
| Repeated scrape usable rate | 27/27 |
| Repeated scrape API success rate | 27/27 |
| Repeated scrape p50 latency | 1,696.97 ms |
| Repeated scrape p95 latency | 4,823.02 ms |
| Format tests with usable field output | 2/8 |
| Map tests with returned links | 0/6 |
| Crawl jobs completed | 3/3 |
| Batch scrape jobs completed | 1/1 |
| Search tests returning data | 0/1 |
| Error tests with explicit non-success signal | 2/2 |

The main practical takeaway: self-hosted Firecrawl worked well for Markdown-oriented scrape, crawl, and small batch scrape tests, but the tested self-hosted setup had clear gaps around map/search, screenshot, PDF parsing, and LLM-dependent JSON/summary extraction.

## Repository Layout

| Path | Contents |
|---|---|
| `scripts/firecrawl_selfhost_authority_benchmark_2026_06_08.py` | Benchmark runner |
| `results/selfhost-authority-20260608T064955Z/report.md` | Human-readable benchmark report |
| `results/selfhost-authority-20260608T064955Z/benchmark.json` | Aggregate benchmark JSON |
| `results/selfhost-authority-20260608T064955Z/*.json` | Individual endpoint responses |
| `blog/firecrawl-api-review-ke-shen-blog-2026-06-08.md` | Review article draft |
| `assets/*.png` | Generated article illustrations |
| `config/docker-compose.override.yaml` | GHCR-image override used to avoid rebuilding Firecrawl locally |

## Reproduce

Clone Firecrawl next to this repository:

```bash
git clone --depth 1 https://github.com/firecrawl/firecrawl.git ../firecrawl-selfhost-test
cp config/docker-compose.override.yaml ../firecrawl-selfhost-test/docker-compose.override.yaml
cd ../firecrawl-selfhost-test
```

Create a local `.env` for the self-hosted stack. The original run used local-only values like:

```env
PORT=3002
HOST=0.0.0.0
USE_DB_AUTHENTICATION=false
BULL_AUTH_KEY=LOCAL_REVIEW_ONLY
REDIS_URL=redis://redis:6379
REDIS_RATE_LIMIT_URL=redis://redis:6379
PLAYWRIGHT_MICROSERVICE_URL=http://playwright-service:3000/scrape
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=postgres
NUM_WORKERS_PER_QUEUE=2
CRAWL_CONCURRENT_REQUESTS=2
MAX_CONCURRENT_JOBS=1
BROWSER_POOL_SIZE=1
LOGGING_LEVEL=INFO
ALLOW_LOCAL_WEBHOOKS=true
X402_ENABLED=false
```

Start the local stack:

```bash
docker compose up -d
```

From this repository, rerun the benchmark:

```bash
FIRECRAWL_BASE_URL=http://localhost:3002 \
FIRECRAWL_DIR=../firecrawl-selfhost-test \
python3 scripts/firecrawl_selfhost_authority_benchmark_2026_06_08.py
```

New results are written to `results/selfhost-authority-<timestamp>/`.

## Notes

- The script disables cache for repeated scrape timing with `maxAge=0`.
- `api_success` means the API returned a successful response.
- `usable` means the response also contained non-empty Markdown and expected terms where those were defined.
- LLM-dependent features were intentionally tested without an LLM provider key to show behavior in a minimal self-hosted setup.
