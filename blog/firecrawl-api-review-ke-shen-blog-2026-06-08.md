# Self-Hosted Firecrawl Review: Can This Open-Source Scraper API Replace a Cloud Web Scraping Service?

![Firecrawl API review illustration](assets/firecrawl-api-review-hero-2026-06-08.png)

If you search for "AI web scraping API" long enough, Firecrawl will show up.

That does not automatically mean you should use its cloud. GitHub stars are a signal, not a procurement process. And "open source" does not magically turn a web scraping product into free proxy infrastructure, managed queues, anti-bot handling, compliance controls, and production reliability while you go make coffee. It would be nice. It is not how this stuff works.

Still, Firecrawl is interesting for a real reason: you can run the open-source scraper API yourself. It is trying to solve the part of web scraping that most teams underestimate. Not fetching HTML. That is the easy bit. The hard bit is turning messy web pages into clean Markdown, useful links, screenshots, and structured JSON that an AI workflow can actually use without burning half its context window on nav bars and cookie banners.

So here is the practical review: what Firecrawl opens up as a self-hosted scraper, what I actually ran locally, where the open-source version helps, and where you should slow down before assuming it replaces a managed scraping vendor.

## What I Actually Ran

First, a caveat. I did not have a Firecrawl cloud API key in this environment, so I treated the cloud as optional and tested what matters for the open-source question: can we run Firecrawl as our own scraper? I did run the hosted auth boundary, SDK install/import checks, direct public URL baselines, and a real self-hosted Firecrawl instance from the GitHub repo.

That is the right test for this question. A hosted benchmark tells you how good Firecrawl's cloud is. A self-hosted benchmark tells you whether the open-source project is useful as your own scraper.

Here is the test environment:

| Item | Result |
|---|---|
| Python | 3.14.2 |
| Node | v22.22.3 |
| npm | 10.9.8 |
| curl | 8.7.1 |
| jq | 1.7.1 |
| Docker CLI | 29.4.3 |
| Docker daemon after Colima start | 29.2.1 |
| npm `firecrawl` package | 4.25.2 |
| PyPI `firecrawl-py` package | 4.28.2 |

The Python SDK installed and imported successfully:

```bash
python3 -m venv .firecrawl-review-venv
.firecrawl-review-venv/bin/python -m pip install firecrawl-py
.firecrawl-review-venv/bin/python - <<'PY'
import importlib.metadata as m
from firecrawl import Firecrawl
print(m.version("firecrawl-py"))
print(Firecrawl)
PY
```

It did emit two Pydantic warnings about a field named `json` shadowing a parent `BaseModel` attribute in monitor-related types. Not fatal. Still worth noting. If you are the kind of person who hates noisy imports in CI (reasonable), you will notice it.

### Hosted API Probe

With no `FIRECRAWL_API_KEY` set, I sent a basic `POST /v2/scrape` request:

```bash
curl -X POST https://api.firecrawl.dev/v2/scrape \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com","formats":["markdown"],"maxAge":0}'
```

Result:

| Test | Endpoint | Status | Time | Result |
|---|---|---:|---:|---|
| No-key auth probe | `/v2/scrape` | 401 | 710.71 ms | `Unauthorized` |

So yes, the hosted API requires a key. This is expected, but it is still the first thing to verify before building an evaluation workflow around it.

### Public URL Baseline

I also fetched the target pages directly, to confirm the local network could reach them and to get baseline response sizes:

| URL | Status | Time | Bytes | HTML? |
|---|---:|---:|---:|---|
| `https://example.com` | 200 | 484.45 ms | 528 | yes |
| `https://docs.firecrawl.dev` | 200 | 2499.59 ms | 1,386,331 | yes |
| `https://docs.firecrawl.dev/llms.txt` | 200 | 932.63 ms | 21,652 | no |
| `https://httpbin.org/status/404` | 404 | 2977.56 ms | 0 | no |

This matters because if direct fetches fail, a Firecrawl failure tells you less. In this run, the network was fine.

### Self-Hosting Test

I also tried the open-source route. This is the part that answers the obvious question: "If Firecrawl is open source, why not just use it?"

You can. You just use your own local API instead of Firecrawl's hosted API.

```bash
git clone --depth 1 https://github.com/firecrawl/firecrawl.git firecrawl-selfhost-test
cd firecrawl-selfhost-test
```

I created a minimal `.env` for local self-hosting:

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

Then I ran:

```bash
docker compose up --build -d
```

That first source-build path was rough:

- Colima started successfully.
- Docker daemon became available.
- `nuq-postgres` built from cache.
- `playwright-service` built successfully.
- Playwright downloaded Chromium for Testing: 185.7 MiB.
- Playwright also downloaded Chromium Headless Shell: 109.4 MiB.
- The API image reached `pnpm install --frozen-lockfile`.
- That step sat for more than 6 minutes with almost no CPU and no new output.
- I stopped the build rather than pretending it completed. Very scientific. Also very annoying.

Then I switched to the official GHCR images shown in the project's compose comments:

```yaml
services:
  api:
    image: ghcr.io/firecrawl/firecrawl:latest
    build: null

  playwright-service:
    image: ghcr.io/firecrawl/playwright-service:latest
    build: null

  nuq-postgres:
    image: ghcr.io/firecrawl/nuq-postgres:latest
    build: null
```

That worked. After resetting the local Docker volumes to avoid an old Postgres password mismatch, the stack came up:

| Service | Result |
|---|---|
| API | running on `localhost:3002` |
| Redis | running |
| RabbitMQ | running and healthy |
| Playwright service | running |
| NUQ Postgres | running, with an amd64 image under Apple Silicon emulation |

The self-hosted scrape test succeeded:

```bash
curl -X POST http://localhost:3002/v2/scrape \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com","formats":["markdown"],"onlyMainContent":true,"maxAge":0,"timeout":30000}'
```

Result:

| Test | Status | Time | Result |
|---|---:|---:|---|
| Self-host `scrape` on `example.com` | 200 | 0.846s | success, 180 Markdown chars, title `Example Domain` |
| Self-host `scrape` on `docs.firecrawl.dev` | 200 | 4.074s | success, 9,591 Markdown chars, 29 links, title `Introduction \| Firecrawl` |
| Self-host `map` on `docs.firecrawl.dev` | 200 | 1.080s | success, but 0 links returned |
| Self-host `extract` on `example.com` without OpenAI key | 200 | near-instant | success response with an async id and a deprecation warning; no useful extracted data |
| Self-host small `crawl` on `docs.firecrawl.dev`, limit 3 | 200 start, then completed | about 4s to completion after polling | 3/3 pages, data_count 3 |

The Python SDK also worked against the self-hosted API:

```python
from firecrawl import Firecrawl

app = Firecrawl(api_url="http://localhost:3002")
res = app.scrape(
    "https://example.com",
    formats=["markdown"],
    only_main_content=True,
    timeout=30000,
)
```

It returned a `firecrawl.v2.types.Document` with title `Example Domain` and 180 Markdown characters.

After the broader self-hosting attempt, Docker reported:

| Docker usage | Result |
|---|---:|
| Images | 22.82 GB |
| Build cache | 12.71 GB |
| Containers running after successful GHCR start | 5 |

So my self-hosting verdict from this run is blunt: Firecrawl is usable without a hosted API key if you self-host it. But the practical path is to use the prebuilt images, not build the whole stack locally on your first try. It is a serious backend/browser stack, not a tiny CLI tool. Budget time, disk, RAM, and patience. Especially patience.

### Actual Benchmark Results

After getting the self-hosted stack stable, I ran a fuller benchmark against the local API at `http://localhost:3002`. The sample set was intentionally modest and polite: `example.com`, IANA's example-domain page, Firecrawl's own test site, `quotes.toscrape.com`, `books.toscrape.com`, Firecrawl docs, Firecrawl's `llms.txt`, a W3C dummy PDF, and a controlled 404 page on `example.com`.

The results:

| Area | Result |
|---|---:|
| Direct fetch 2xx/3xx reachability | 10/11 |
| Repeated scrape API success | 27/27 |
| Repeated scrape usable output | 27/27 |
| Scrape p50 latency | 1,697 ms |
| Scrape p95 latency | 4,823 ms |
| Format capability tests with usable field output | 2/8 |
| Map tests with returned links | 0/6 |
| Crawl jobs completed | 3/3 |
| Batch scrape jobs completed | 1/1 |
| Search tests with returned data | 0/1 |
| Error-handling tests with explicit error signal | 2/2 |

Scrape was clearly the strongest part of the run. I ran each main target three times with `maxAge=0`, so the numbers below are not cache-warmed victory laps:

| Target | Runs | Usable | p50 | p95 | Median output |
|---|---:|---:|---:|---:|---|
| `example.com` | 3 | 3 | 752 ms | 1,063 ms | 180 Markdown chars, 1 link |
| IANA example domains | 3 | 3 | 2,331 ms | 2,576 ms | 930 Markdown chars, 3 links |
| Firecrawl test site | 3 | 3 | 1,137 ms | 1,574 ms | 1,125 Markdown chars, 3 links |
| `quotes.toscrape.com` | 3 | 3 | 1,931 ms | 2,082 ms | 4,318 Markdown chars, 46 links |
| `quotes.toscrape.com/js/` | 3 | 3 | 2,159 ms | 2,199 ms | 1,574 Markdown chars, 2 links |
| `books.toscrape.com` | 3 | 3 | 1,497 ms | 2,303 ms | 9,222 Markdown chars, 22 links |
| Books product page | 3 | 3 | 1,697 ms | 1,854 ms | 1,913 Markdown chars, 3 links |
| `docs.firecrawl.dev` | 3 | 3 | 5,059 ms | 5,917 ms | 9,591 Markdown chars, 29 links |
| Firecrawl `llms.txt` | 3 | 3 | 1,044 ms | 1,213 ms | 21,898 Markdown chars, 0 links |

This is a real positive result. The self-hosted scraper handled static pages, a JavaScript-rendered practice page, ecommerce listing and product pages, a documentation homepage, and a plain-text docs manifest. The Markdown output was generally readable, and scrape responses returned useful links when the source page actually had links.

The failures and rough edges are just as important:

- The PDF test failed with `All scraping engines failed`, using the PDF engine.
- The 404 test returned top-level HTTP 200 and Firecrawl `success: true`, but the response metadata correctly included `statusCode: 404` and `error: Not Found`. In production, you need to inspect metadata, not just the top-level success flag.
- `/v2/map` returned zero links in all six variants I tested. Two current-docs-style payloads returned `success: true` with warnings; four legacy/local-OpenAPI-style payloads were rejected with 400. Scrape returned links on the same kinds of pages, so I would not rely on Map from this self-host setup without more investigation.
- `/v2/search` returned `success: true` but no results. In this self-host environment, I did not configure SearxNG or another search backend.
- JSON extraction via `/v2/scrape` with a `{type: "json"}` format returned `success: true` and metadata, but no useful JSON object without an OpenAI-compatible LLM key. `/v2/extract` also warned that it is deprecated in favor of `/v2/scrape`.
- Summary failed with a 500 without an LLM key. Screenshot failed with a 500 and no scraping engine listed. The `html`, `rawHtml`, `links`, and `images` formats worked; the LLM- and screenshot-adjacent formats did not in this local setup.
- Legacy fields like `jsonOptions`, `parsePDF`, and `ignoreSitemap` were rejected by the v2 API. This matters because the cloned repo's local OpenAPI file and current v2 behavior were not always aligned.

Small crawls worked well once I used the current v2 payload shape. I ran three crawl jobs: `quotes.toscrape.com` limit 5, `books.toscrape.com` limit 5, and a `books.toscrape.com` crawl filtered with `includePaths`. They completed 5/5, 5/5, and 4/4 respectively. A three-URL batch scrape also completed 3/3.

Resource usage after the run was not tiny:

| Container | Observed usage after benchmark |
|---|---:|
| `firecrawl-api-1` | ~2.45 GiB RAM |
| `firecrawl-playwright-service-1` | ~197 MiB RAM |
| `firecrawl-rabbitmq-1` | ~131 MiB RAM |
| `firecrawl-nuq-postgres-1` | ~188 MiB RAM |
| `firecrawl-redis-1` | ~9 MiB RAM |

The API container is the heavy one. Again: this is infrastructure, not a script.

## What Firecrawl Is

Firecrawl is a web data API for scraping, searching, crawling, mapping, and extracting content from websites. Its main pitch is simple: give it a URL or website, get back AI-friendly content. The important bit for this review: that API can be Firecrawl's hosted endpoint, or it can be your own `localhost:3002` self-hosted instance.

As of June 8, 2026, the main GitHub repository is `firecrawl/firecrawl`, with GitHub showing roughly 125k stars and 7.5k forks. The project README lists core endpoints and features including:

- Search
- Scrape
- Interact
- Agent
- Crawl
- Map
- Batch Scrape

The hosted API runs on `https://api.firecrawl.dev`, while the self-hosted API in my test ran on `http://localhost:3002`. The current API reference is on v2. There are SDKs for languages like Python and Node.js. I checked the package state while preparing this review: `firecrawl-py` on PyPI is at version `4.28.2`, and the npm package `firecrawl` is at version `4.25.2`.

That is the good kind of boring. Maintained SDKs matter.

Firecrawl's core output formats include Markdown, HTML, raw HTML, links, images, screenshots, summaries, branding information, change tracking, and JSON extraction. The important one for AI teams is Markdown. A good Markdown extraction can save you from writing a whole pile of custom cleanup code. A bad one gives your LLM a beautifully formatted pile of junk.

## The Real Question: Is Firecrawl Worth Testing?

Yes. Very much so.

But not with one URL.

One successful scrape tells you almost nothing. Many scraping tools look great on `example.com` and fall apart the moment you give them a SaaS pricing page, a JavaScript-heavy docs site, a PDF, or a blog with four layers of layout noise.

The right way to evaluate Firecrawl is to test it against the pages your workflow actually cares about. If your use case is "summarize product docs for an AI agent," test docs. If your use case is "monitor competitor pricing," test pricing pages. If your use case is "extract leads from public directories," test directories and be very careful about compliance. For obvious reasons.

Here is the test plan I would use.

## Firecrawl Test Plan

Use at least 20 URLs for a production decision. Less than that and you are probably testing your optimism, not the API. In this review, I ran a focused self-hosted benchmark with 27 repeated scrape attempts plus edge, format, map, crawl, batch, search, and error-handling checks. The plan below is the fuller version I would run before trusting Firecrawl on a real internal URL set.

| Page Type | What It Tests | What To Watch |
|---|---|---|
| Static documentation pages | Markdown quality | Headings, code blocks, links, table formatting |
| Blog posts | Main content extraction | Whether nav, footer, ads, and cookie text leak in |
| JavaScript-heavy pages | Browser rendering | Missing content, timeout behavior, screenshots |
| Pricing pages | Structured extraction | Plan names, prices, billing periods, feature lists |
| PDFs or DOCX files | Parser support | Accuracy, formatting, credit cost |
| Small docs/blog sites | Map and Crawl | URL coverage, duplicates, crawl completion |
| Error or restricted pages | Failure handling | 404s, 429s, robots behavior, timeouts |

For each request, record:

- HTTP status
- Success or failure
- Response time
- Markdown length
- Whether the title and main content were correct
- Whether layout junk leaked in
- Whether important links survived
- Credits used
- Error message quality

For crawl jobs, also record:

- Total pages discovered
- Completed pages
- Empty pages
- Duplicate URLs
- Crawl duration
- `creditsUsed`
- Whether pagination or sitemap handling behaved as expected

And for JSON extraction, do not just check whether the response matches your schema. That is table stakes. Check whether the data is true.

LLM extraction can return a perfectly valid JSON object containing completely wrong information. The schema is not a lie detector.

## The API Calls I Would Run First

Start with `POST /v2/scrape`. Keep it boring. For self-hosting, point at `http://localhost:3002`. For Firecrawl cloud, swap `BASE_URL` for `https://api.firecrawl.dev` and add the bearer token.

```bash
BASE_URL="http://localhost:3002"

curl --request POST \
  --url "${BASE_URL}/v2/scrape" \
  --header "Content-Type: application/json" \
  --data '{
    "url": "https://docs.firecrawl.dev",
    "formats": ["markdown"],
    "onlyMainContent": true,
    "maxAge": 0,
    "timeout": 30000
  }'
```

The important settings here are `formats`, `onlyMainContent`, and `maxAge`.

`onlyMainContent` tells Firecrawl to focus on the main page content. This is exactly what most AI workflows want. `maxAge: 0` is useful for benchmarking because Firecrawl's default caching can make results faster than a fresh scrape. Caching is useful in production, but it can make your test numbers lie to you.

Next, test URL discovery with `POST /v2/map`.

```bash
BASE_URL="http://localhost:3002"

curl --request POST \
  --url "${BASE_URL}/v2/map" \
  --header "Content-Type: application/json" \
  --data '{
    "url": "https://docs.firecrawl.dev",
    "sitemap": "include",
    "includeSubdomains": false,
    "ignoreQueryParameters": true,
    "limit": 100
  }'
```

This tells you whether Firecrawl can discover the pages you care about before you spend credits crawling them.

Then test `POST /v2/crawl`, but keep the first run small.

```bash
BASE_URL="http://localhost:3002"

curl --request POST \
  --url "${BASE_URL}/v2/crawl" \
  --header "Content-Type: application/json" \
  --data '{
    "url": "https://docs.firecrawl.dev",
    "limit": 20,
    "maxDiscoveryDepth": 1,
    "sitemap": "include",
    "ignoreQueryParameters": true,
    "delay": 1,
    "scrapeOptions": {
      "formats": ["markdown"],
      "onlyMainContent": true,
      "maxAge": 0
    }
  }'
```

I like adding `delay` on early tests. It is slower, yes, but it makes the test more polite and easier to reason about. There is no prize for accidentally hammering a docs site while evaluating a crawler.

For structured extraction, test something with a schema. On current v2, use `POST /v2/scrape` with a JSON format object. On self-host, this depends on having an OpenAI-compatible LLM provider configured. In my no-LLM-key run, the JSON format returned `success: true` and metadata, but no useful JSON object. `/v2/extract` also returned a deprecation warning pointing back to `/v2/scrape`.

```bash
BASE_URL="http://localhost:3002"

curl --request POST \
  --url "${BASE_URL}/v2/scrape" \
  --header "Content-Type: application/json" \
  --data '{
    "url": "https://example.com/pricing",
    "formats": [
      {
        "type": "json",
        "prompt": "Extract pricing plans from this page.",
        "schema": {
          "type": "object",
          "properties": {
            "plans": {
              "type": "array",
              "items": {
                "type": "object",
                "properties": {
                  "name": {"type": "string"},
                  "price": {"type": "string"},
                  "billingPeriod": {"type": "string"},
                  "features": {
                    "type": "array",
                    "items": {"type": "string"}
                  }
                },
                "required": ["name", "price"]
              }
            }
          },
          "required": ["plans"]
        }
      }
    ],
    "onlyMainContent": true,
    "maxAge": 0
  }'
```

If you are self-hosting, run this once without a model provider just to verify failure behavior, then again with your actual provider configured. The difference matters. A `success: true` response with metadata but no extracted JSON is not a useful extraction result.

For batch workflows, also test `POST /v2/batch/scrape` before building your own queue around repeated single-page scrape calls.

```bash
BASE_URL="http://localhost:3002"

curl --request POST \
  --url "${BASE_URL}/v2/batch/scrape" \
  --header "Content-Type: application/json" \
  --data '{
    "urls": [
      "https://example.com",
      "https://quotes.toscrape.com/",
      "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    ],
    "formats": ["markdown", "links"],
    "onlyMainContent": true,
    "ignoreInvalidURLs": true,
    "maxAge": 0
  }'
```

This is where Firecrawl gets genuinely useful. If the extraction is accurate, you can skip a lot of brittle selector logic. If it is not accurate, you need validation, review, or a narrower prompt.

No magic. Just engineering.

## What Firecrawl Gets Right

Firecrawl's best idea is that web data for AI should not start as raw HTML.

That sounds obvious after you say it. It is not how many scraping stacks are built. Traditional scraping tools often make you choose between low-level control and endless cleanup work. Firecrawl starts closer to the output most AI apps want.

The API design is also sensible. Scrape one page. Map URLs. Crawl a site. Extract structured data. Search the web. These are different jobs, and Firecrawl treats them as different jobs instead of trying to cram everything into one vague "scrape" endpoint.

The v2 API also has useful practical controls:

- `onlyMainContent` for cleaner extraction
- `maxAge` for cache behavior
- `includeTags` and `excludeTags` for targeted cleanup
- `timeout` for failing fast
- `delay` and `maxConcurrency` for crawl control
- `storeInCache` and `zeroDataRetention` for data handling decisions
- `proxy` options like `basic`, `stealth`, and `auto`

That last part matters. Real scraping is not just "can I fetch the URL?" It is timeouts, cache freshness, queueing, retries, robots, proxies, JavaScript rendering, and cost.

Firecrawl does not remove those concerns. It gives you knobs for them.

## Where Firecrawl Can Bite You

The first risk is infrastructure cost.

If you self-host, you are not paying Firecrawl credits, but you are still paying. The bill just moves to machines, browser workers, queues, logs, maintenance, proxies, and whoever has to debug the thing at 11 p.m. If you use the hosted API, Firecrawl's rate limit docs show different request and concurrency limits by plan. Either way, large-scale crawling has a cost. The only question is where it shows up.

The second risk is false confidence from clean-looking output.

Markdown can look tidy and still be incomplete. JSON can validate and still be wrong. A crawl can return 20 pages and still miss the 5 pages you actually needed. This is why the test plan matters more than the demo.

The third risk is self-hosting assumptions.

Firecrawl is open source, but "I can self-host it" and "I get the same thing as the cloud product" are not the same sentence. The README states that the main project is primarily AGPL-3.0, while SDKs and some UI components are MIT. The docs also note that self-hosted Firecrawl does not always support every cloud capability. In particular, `/agent` and `/browser` are not fully available in self-hosting according to the self-hosting docs.

Self-hosting is still valuable. It gives teams more control over data, environment, and experimentation. But it also gives them maintenance work. Redis. Playwright services. Environment variables. LLM provider configuration. Resource limits. Queue behavior. Logs. Debugging.

Infrastructure has a way of sending invoices even when the software is free.

## Self-Hosted Firecrawl vs Firecrawl Cloud

Self-host if:

- you want Firecrawl to be your own internal scraper API
- you need tighter control over data flow
- you are comfortable running browser infrastructure
- your target pages are relatively manageable
- you want to plug scraping into internal workflows without sending jobs to a vendor API
- you understand the AGPL implications

Use the hosted API if:

- you want to ship quickly
- you do not want to run Redis, RabbitMQ, Postgres, Playwright, and workers
- you need stronger handling for messy websites
- their cloud reliability and proxy setup are worth more than your engineering time
- your data policy allows a hosted provider

For our purposes, the important result is simple: we do not need their cloud to use Firecrawl. We can run the open-source version as our own scraper. The cloud is a convenience layer, not the only product.

## Firecrawl vs Thunderbit

This comparison comes up because both tools live in the web data world. But they are built for different users.

Firecrawl is developer-first. It gives you an API, SDKs, crawl jobs, structured extraction, and self-hosting options. If you are building an AI agent, RAG pipeline, internal data system, or monitoring backend, Firecrawl makes sense.

Thunderbit is built more for business users and teams who want to extract data from websites without writing a crawler. Our tool is a Chrome extension with AI-assisted field detection, subpage scraping, scheduled scraping, and exports to tools like Sheets. It is better when the user is an ops person, marketer, sales analyst, researcher, or founder who wants the data without managing an API.

The short version:

- Choose Firecrawl if your product needs a web data API.
- Choose Thunderbit if your team needs a practical AI web scraper they can use directly.
- Use both if your workflow has developers building infrastructure and non-technical teammates collecting or checking data.

That last one happens more often than people expect.

## My Verdict

Firecrawl is absolutely worth testing if you want an open-source scraper API for AI workflows that need web context.

Its strongest use case is not generic scraping. It is turning web pages into usable input for AI systems: Markdown, links, crawl results, and structured JSON. If your current stack is a pile of Playwright scripts, HTML cleanup functions, and increasingly suspicious regex, a self-hosted Firecrawl instance could save you real time.

But I would not adopt it blindly.

Before you commit, run a focused benchmark on your own URLs. Measure Markdown quality, structured extraction accuracy, crawl coverage, latency, resource usage, and failure behavior. Test with cache disabled once, then test with cache enabled the way you would use it in production. Check whether self-hosting actually supports the endpoints you care about. Read the license.

Firecrawl is not a free magic crawler. It is a serious open-source scraper API for teams that want web data in an AI-ready shape and are willing to run the infrastructure.

That is a useful thing. Just test it like an engineer, not like someone got hypnotized by a GitHub badge.

## Practical Scorecard

| Category | Rating | Notes |
|---|---:|---|
| Scrape quality | 4.5/5 | 27/27 repeated scrape attempts produced usable Markdown in this low-volume test set |
| Crawl and batch reliability | 4/5 | 3/3 crawl jobs and 1/1 batch job completed, but only at small limits |
| Map endpoint | 1.5/5 | 0/6 map tests returned links; current payloads warned, legacy payloads were rejected |
| Structured JSON and summaries | 2/5 | No useful JSON or summary output without configuring an OpenAI-compatible LLM provider |
| Format breadth | 3/5 | `html`, `rawHtml`, `links`, and `images` worked; screenshot and PDF failed in this run |
| Error signaling | 3/5 | Invalid URL returned 400; target 404 appeared in metadata but top-level API response was still `success: true` |
| Developer experience | 4/5 | SDK worked against `api_url="http://localhost:3002"`; v2 payload changes require attention |
| Self-host operations | 3/5 | GHCR image path worked; source build stalled; API container used ~2.45 GiB RAM |
| Overall self-host fit | 3.5/5 | Strong as a scrape/crawl API for controlled internal use, but not a drop-in cloud replacement |

## FAQ

### Is Firecrawl open source?

Yes. The main Firecrawl repository is open source and primarily licensed under AGPL-3.0. The README notes that SDKs and some UI components use MIT licenses. If you are using it commercially, talk to someone who understands open-source licensing before you build it into a product.

### Is Firecrawl better than Scrapy or Playwright?

Not exactly. Scrapy and Playwright are lower-level tools. Firecrawl is a higher-level API designed to return cleaner, AI-ready data. If you need full control, use lower-level tools. If you want to ship a web data pipeline faster, Firecrawl is more convenient.

### Can Firecrawl handle JavaScript-heavy pages?

It is designed to handle modern web pages, including browser-based workflows, but you should test your specific sites. JavaScript rendering is one of those areas where vendor claims and your target URL may have a complicated relationship.

### Can I self-host Firecrawl?

Yes. The docs provide a self-hosting path with Docker Compose. Just remember that self-hosting comes with setup and maintenance work, and the self-hosted version does not necessarily include every cloud feature.

### What is the biggest mistake when evaluating Firecrawl?

Testing one easy URL and calling it done. The second biggest mistake is trusting structured JSON without comparing it against the source page. Both are fixable. Run a real test set.

## Run Artifacts

I saved the self-host benchmark runner and raw outputs in a public evidence repository:

- Evidence repo: [thunderbit-operations/firecrawl-selfhost-review-benchmark](https://github.com/thunderbit-operations/firecrawl-selfhost-review-benchmark)
- Authority benchmark runner: `scripts/firecrawl_selfhost_authority_benchmark_2026_06_08.py`
- Authority benchmark report: `results/selfhost-authority-20260608T064955Z/report.md`
- Raw authority benchmark JSON: `results/selfhost-authority-20260608T064955Z/benchmark.json`
- Individual endpoint responses: `results/selfhost-authority-20260608T064955Z/`
- Generated illustrations: `assets/`

To rerun the self-host benchmark while `http://localhost:3002` is up:

```bash
FIRECRAWL_BASE_URL=http://localhost:3002 \
FIRECRAWL_DIR=../firecrawl-selfhost-test \
python3 scripts/firecrawl_selfhost_authority_benchmark_2026_06_08.py
```

## Sources

- [Firecrawl GitHub repository](https://github.com/firecrawl/firecrawl)
- [Firecrawl self-hosted benchmark evidence repo](https://github.com/thunderbit-operations/firecrawl-selfhost-review-benchmark)
- [Firecrawl README](https://github.com/firecrawl/firecrawl/blob/main/README.md)
- [Firecrawl LICENSE](https://github.com/firecrawl/firecrawl/blob/main/LICENSE)
- [Firecrawl API v2 introduction](https://docs.firecrawl.dev/api-reference/v2-introduction)
- [Scrape API](https://docs.firecrawl.dev/api-reference/v2-endpoint/scrape)
- [Map API](https://docs.firecrawl.dev/api-reference/v2-endpoint/map)
- [Crawl API](https://docs.firecrawl.dev/api-reference/v2-endpoint/crawl-post)
- [Extract API](https://docs.firecrawl.dev/api-reference/v2-endpoint/extract)
- [Rate limits](https://docs.firecrawl.dev/rate-limits)
- [Self-hosting Firecrawl](https://docs.firecrawl.dev/contributing/self-host)
- [PyPI: firecrawl-py](https://pypi.org/project/firecrawl-py/)
- [npm: firecrawl](https://www.npmjs.com/package/firecrawl)
