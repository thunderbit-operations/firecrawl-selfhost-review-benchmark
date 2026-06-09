# Firecrawl Self-Hosted Authority Benchmark

- Run ID: `20260608T064955Z`
- Base URL: `http://localhost:3002`
- Started at: `2026-06-08T06:49:55.201606+00:00`
- Completed at: `2026-06-08T06:52:23.253437+00:00`

## Method Notes

- Self-hosted Firecrawl was tested locally, not the hosted Firecrawl cloud.
- Repeated scrape tests used `maxAge=0` to avoid cache-skewed latency.
- `api_success` means Firecrawl returned a successful API response. `usable` means the response also contained non-empty Markdown and at least one expected term when terms were defined.
- No proxy, captcha-solving service, or OpenAI-compatible LLM key was configured.
- The test set uses public documentation and purpose-built scraping practice sites at low volume.

## Executive Summary

- Direct fetch reachability: `10/11`
- Repeated scrape usable rate: `27/27`
- Repeated scrape API success rate: `27/27`
- Repeated scrape p50 latency: `1696.97 ms`
- Repeated scrape p95 latency: `4823.02 ms`
- Format capability tests with usable field output: `2/8`
- Map tests with returned links: `0/6`
- Crawl jobs completed: `3/3`
- Batch scrape jobs completed: `1/1`
- Search returned data: `0/1`
- Error handling tests with explicit non-success signal: `2/2`

## Repeated Scrape Tests

| Target | Category | Runs | API success | Usable | Term match | p50 ms | p95 ms | Median chars | Median links |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| example_static | simple static page | 3 | 3 | 3 | 3 | 751.94 | 1063.36 | 180 | 1 |
| iana_example_domains | stable reference page | 3 | 3 | 3 | 3 | 2330.98 | 2576.1 | 930 | 3 |
| firecrawl_test_site | Firecrawl-maintained test site | 3 | 3 | 3 | 3 | 1136.62 | 1574.35 | 1125 | 3 |
| quotes_static | static scraping practice site | 3 | 3 | 3 | 0 | 1931.2 | 2081.5 | 4318 | 46 |
| quotes_js | JavaScript-rendered practice site | 3 | 3 | 3 | 0 | 2158.51 | 2198.68 | 1574 | 2 |
| books_home | ecommerce-style listing page | 3 | 3 | 3 | 0 | 1497.15 | 2303.1 | 9222 | 22 |
| books_product | ecommerce product page | 3 | 3 | 3 | 3 | 1696.97 | 1853.56 | 1913 | 3 |
| firecrawl_docs | documentation site | 3 | 3 | 3 | 3 | 5059.46 | 5916.62 | 9591 | 29 |
| firecrawl_llms_txt | plain text docs manifest | 3 | 3 | 3 | 3 | 1043.83 | 1212.77 | 21898 | 0 |

## Edge Scrape Tests

| Target | Category | HTTP | Target status | API success | Error signal | Usable | Time ms | Markdown chars | Error / warning |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| dummy_pdf | PDF file | 500 | None | False | True | False | 206.59 | 0 | All scraping engines failed to retrieve content from this URL. Engines tried: [pdf]. This usually happens when: (1) The URL is invalid or the page doesn't exist |
| example_404 | 404 response | 200 | 404 | True | True | False | 600.95 | 180 |  |

## Format Capability Tests

| Test | HTTP | Success | Time ms | Markdown | HTML | rawHTML | Links | Images | Screenshot | Summary | JSON | Error / warning |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| html_raw_links | 200 | True | 595.05 | 180 | 258 | 528 | 1 | 0 | False | 0 | False |  |
| images_on_books | 200 | True | 1531.19 | 9222 | 0 | 0 | 22 | 20 | False | 0 | False |  |
| screenshot_viewport | 500 | False | 8.36 | 0 | 0 | 0 | 0 | 0 | False | 0 | False | All scraping engines failed to retrieve content from this URL. Engines tried: []. This usually happens when: (1) The URL is invalid or the page doesn't exist (4 |
| summary_without_llm_key | 500 | False | 585.32 | 0 | 0 | 0 | 0 | 0 | False | 0 | False | An error occurred. Please check your logs for more details. Error ID: 019ea600-7cd6-7188-a441-32fbdd4ff0f9 |
| json_object_format_without_llm_key | 200 | True | 475.64 | 0 | 0 | 0 | 0 | 0 | False | 0 | False |  |
| json_legacy_options_without_llm_key | 400 | False | 3.82 | 0 | 0 | 0 | 0 | 0 | False | 0 | False | Unrecognized key in body -- please review the v2 API documentation for request body changes |
| pdf_parse_true | 400 | False | 6.71 | 0 | 0 | 0 | 0 | 0 | False | 0 | False | Unrecognized key in body -- please review the v2 API documentation for request body changes |
| pdf_parse_false | 400 | False | 12.25 | 0 | 0 | 0 | 0 | 0 | False | 0 | False | Unrecognized key in body -- please review the v2 API documentation for request body changes |

## Map Tests

| Test | Payload style | HTTP | Success | Time ms | Links | Warning / error |
|---|---|---:|---:|---:|---:|---|
| current_docs_books_include | current-docs-style | 200 | True | 1791.19 | 0 | Only 0 result(s) found. For broader coverage, try mapping the base domain: toscrape.com |
| legacy_books_ignore_sitemap_false | local-openapi-style | 400 | False | 5.76 | 0 | Unrecognized key in body -- please review the v2 API documentation for request body changes |
| legacy_books_sitemap_only | local-openapi-style | 400 | False | 2.99 | 0 | Unrecognized key in body -- please review the v2 API documentation for request body changes |
| legacy_toscrape_root | local-openapi-style | 400 | False | 2.59 | 0 | Unrecognized key in body -- please review the v2 API documentation for request body changes |
| current_docs_firecrawl_include | current-docs-style | 200 | True | 1083.19 | 0 | Only 0 result(s) found. For broader coverage, try mapping the base domain: firecrawl.dev |
| legacy_firecrawl_sitemap_only | local-openapi-style | 400 | False | 3.02 | 0 | Unrecognized key in body -- please review the v2 API documentation for request body changes |

## Crawl And Batch Jobs

| Job | Kind | Start success | Final status | Completed | Total | Data count | Errors | Credits |
|---|---|---:|---|---:|---:|---:|---:|---:|
| crawl_quotes_limit_5_depth_1 | crawl | True | completed | 5 | 5 | 5 | 0 | -1 |
| crawl_books_limit_5_depth_1 | crawl | True | completed | 5 | 5 | 5 | 0 | -1 |
| crawl_books_include_catalogue_limit_5 | crawl | True | completed | 4 | 4 | 4 | 0 | -1 |
| batch_scrape_three_small_urls | batch | True | completed | 3 | 3 | 3 | 0 | -1 |

## Search And Error Handling

| Test | HTTP | Success | Data / Markdown | Time ms | Error / warning |
|---|---:|---:|---:|---:|---|
| search_example_domain | 200 | True | 0 | 205.38 |  |
| invalid_url_validation | 400 | False | 0 | 2.91 | URL must have a valid top-level domain or be a valid path |
| target_404_response | 200 | True | 180 | 465.78 |  |

## Resource Snapshot

| Moment | Container | CPU | Memory | Memory % |
|---|---|---:|---:|---:|
| before | firecrawl-api-1 | 4.32% | 2.388GiB / 7.737GiB | 30.87% |
| before | firecrawl-redis-1 | 0.17% | 8.922MiB / 7.737GiB | 0.11% |
| before | firecrawl-rabbitmq-1 | 41.97% | 130.7MiB / 7.737GiB | 1.65% |
| before | firecrawl-playwright-service-1 | 0.00% | 188.6MiB / 4GiB | 4.60% |
| before | firecrawl-nuq-postgres-1 | 2.01% | 154.2MiB / 7.737GiB | 1.95% |
| after_repeated_scrape | firecrawl-api-1 | 1.79% | 2.396GiB / 7.737GiB | 30.97% |
| after_repeated_scrape | firecrawl-redis-1 | 0.12% | 8.922MiB / 7.737GiB | 0.11% |
| after_repeated_scrape | firecrawl-rabbitmq-1 | 13.11% | 130.9MiB / 7.737GiB | 1.65% |
| after_repeated_scrape | firecrawl-playwright-service-1 | 0.12% | 214.8MiB / 4GiB | 5.24% |
| after_repeated_scrape | firecrawl-nuq-postgres-1 | 4.41% | 151.3MiB / 7.737GiB | 1.91% |
| after_all_tests | firecrawl-api-1 | 2.42% | 2.447GiB / 7.737GiB | 31.62% |
| after_all_tests | firecrawl-redis-1 | 0.23% | 8.914MiB / 7.737GiB | 0.11% |
| after_all_tests | firecrawl-rabbitmq-1 | 0.69% | 131.4MiB / 7.737GiB | 1.66% |
| after_all_tests | firecrawl-playwright-service-1 | 0.17% | 197.4MiB / 4GiB | 4.82% |
| after_all_tests | firecrawl-nuq-postgres-1 | 2.06% | 187.9MiB / 7.737GiB | 2.37% |

## Raw Output

- Raw JSON: `results/selfhost-authority-20260608T064955Z/benchmark.json`
- Individual response files: `results/selfhost-authority-20260608T064955Z`
