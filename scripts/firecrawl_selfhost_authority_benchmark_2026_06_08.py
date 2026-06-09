#!/usr/bin/env python3
import json
import os
import re
import statistics
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


BASE_URL = os.environ.get("FIRECRAWL_BASE_URL", "http://localhost:3002").rstrip("/")
REPO_ROOT = Path(__file__).resolve().parents[1]
FIRECRAWL_DIR = Path(os.environ.get("FIRECRAWL_DIR", REPO_ROOT.parent / "firecrawl-selfhost-test"))
RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
OUT_DIR = REPO_ROOT / "results" / f"selfhost-authority-{RUN_ID}"
OUT_DIR.mkdir(parents=True, exist_ok=True)


TARGETS = [
    {
        "name": "example_static",
        "url": "https://example.com",
        "category": "simple static page",
        "expected_terms": ["Example Domain", "Learn more"],
    },
    {
        "name": "iana_example_domains",
        "url": "https://www.iana.org/help/example-domains",
        "category": "stable reference page",
        "expected_terms": ["Example Domains", "documentation"],
    },
    {
        "name": "firecrawl_test_site",
        "url": "https://firecrawl-test-site.vercel.app",
        "category": "Firecrawl-maintained test site",
        "expected_terms": ["Firecrawl Test Site", "stable", "scraping"],
    },
    {
        "name": "quotes_static",
        "url": "https://quotes.toscrape.com/",
        "category": "static scraping practice site",
        "expected_terms": ["Quotes to Scrape", "Goodreads"],
    },
    {
        "name": "quotes_js",
        "url": "https://quotes.toscrape.com/js/",
        "category": "JavaScript-rendered practice site",
        "expected_terms": ["Quotes to Scrape", "Goodreads"],
    },
    {
        "name": "books_home",
        "url": "https://books.toscrape.com/",
        "category": "ecommerce-style listing page",
        "expected_terms": ["Books to Scrape", "A Light in the Attic"],
    },
    {
        "name": "books_product",
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "category": "ecommerce product page",
        "expected_terms": ["A Light in the Attic", "Product Description"],
    },
    {
        "name": "firecrawl_docs",
        "url": "https://docs.firecrawl.dev",
        "category": "documentation site",
        "expected_terms": ["Firecrawl", "Documentation", "API"],
    },
    {
        "name": "firecrawl_llms_txt",
        "url": "https://docs.firecrawl.dev/llms.txt",
        "category": "plain text docs manifest",
        "expected_terms": ["Firecrawl", "docs"],
    },
]


EDGE_TARGETS = [
    {
        "name": "dummy_pdf",
        "url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
        "category": "PDF file",
        "expected_terms": ["dummy", "PDF"],
    },
    {
        "name": "example_404",
        "url": "https://example.com/not-found",
        "category": "404 response",
        "expected_terms": [],
        "expected_error": True,
        "expected_target_status": 404,
    },
]


FORMAT_TESTS = [
    {
        "name": "html_raw_links",
        "url": "https://example.com",
        "payload": {
            "formats": ["markdown", "html", "rawHtml", "links"],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "images_on_books",
        "url": "https://books.toscrape.com/",
        "payload": {
            "formats": ["markdown", "images", "links"],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "screenshot_viewport",
        "url": "https://example.com",
        "payload": {
            "formats": [
                {
                    "type": "screenshot",
                    "fullPage": False,
                    "quality": 60,
                    "viewport": {"width": 800, "height": 600},
                }
            ],
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "summary_without_llm_key",
        "url": "https://example.com",
        "payload": {
            "formats": ["summary"],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "json_object_format_without_llm_key",
        "url": "https://example.com",
        "payload": {
            "formats": [
                {
                    "type": "json",
                    "prompt": "Extract the page title.",
                    "schema": {
                        "type": "object",
                        "properties": {"title": {"type": "string"}},
                        "required": ["title"],
                    },
                }
            ],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "json_legacy_options_without_llm_key",
        "url": "https://example.com",
        "payload": {
            "formats": ["json"],
            "jsonOptions": {
                "prompt": "Extract the page title.",
                "schema": {
                    "type": "object",
                    "properties": {"title": {"type": "string"}},
                    "required": ["title"],
                },
            },
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "pdf_parse_true",
        "url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
        "payload": {
            "formats": ["markdown"],
            "parsePDF": True,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
    {
        "name": "pdf_parse_false",
        "url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
        "payload": {
            "formats": ["markdown"],
            "parsePDF": False,
            "maxAge": 0,
            "timeout": 45000,
        },
    },
]


MAP_TESTS = [
    {
        "name": "current_docs_books_include",
        "url": "https://books.toscrape.com/",
        "payload": {
            "sitemap": "include",
            "includeSubdomains": False,
            "ignoreQueryParameters": True,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "current-docs-style",
    },
    {
        "name": "legacy_books_ignore_sitemap_false",
        "url": "https://books.toscrape.com/",
        "payload": {
            "ignoreSitemap": False,
            "sitemapOnly": False,
            "includeSubdomains": False,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "local-openapi-style",
    },
    {
        "name": "legacy_books_sitemap_only",
        "url": "https://books.toscrape.com/",
        "payload": {
            "ignoreSitemap": False,
            "sitemapOnly": True,
            "includeSubdomains": False,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "local-openapi-style",
    },
    {
        "name": "legacy_toscrape_root",
        "url": "https://toscrape.com/",
        "payload": {
            "ignoreSitemap": False,
            "sitemapOnly": False,
            "includeSubdomains": True,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "local-openapi-style",
    },
    {
        "name": "current_docs_firecrawl_include",
        "url": "https://docs.firecrawl.dev",
        "payload": {
            "sitemap": "include",
            "includeSubdomains": False,
            "ignoreQueryParameters": True,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "current-docs-style",
    },
    {
        "name": "legacy_firecrawl_sitemap_only",
        "url": "https://docs.firecrawl.dev",
        "payload": {
            "ignoreSitemap": False,
            "sitemapOnly": True,
            "includeSubdomains": False,
            "limit": 30,
            "timeout": 30000,
        },
        "style": "local-openapi-style",
    },
]


CRAWL_TESTS = [
    {
        "name": "crawl_quotes_limit_5_depth_1",
        "url": "https://quotes.toscrape.com/",
        "payload": {
            "limit": 5,
            "maxDiscoveryDepth": 1,
            "sitemap": "skip",
            "ignoreQueryParameters": True,
            "delay": 0.5,
            "scrapeOptions": {
                "formats": ["markdown", "links"],
                "onlyMainContent": True,
                "maxAge": 0,
                "timeout": 45000,
            },
        },
    },
    {
        "name": "crawl_books_limit_5_depth_1",
        "url": "https://books.toscrape.com/",
        "payload": {
            "limit": 5,
            "maxDiscoveryDepth": 1,
            "sitemap": "skip",
            "ignoreQueryParameters": True,
            "delay": 0.5,
            "scrapeOptions": {
                "formats": ["markdown", "links"],
                "onlyMainContent": True,
                "maxAge": 0,
                "timeout": 45000,
            },
        },
    },
    {
        "name": "crawl_books_include_catalogue_limit_5",
        "url": "https://books.toscrape.com/",
        "payload": {
            "limit": 5,
            "maxDiscoveryDepth": 1,
            "sitemap": "skip",
            "ignoreQueryParameters": True,
            "includePaths": ["catalogue/.*"],
            "delay": 0.5,
            "scrapeOptions": {
                "formats": ["markdown", "links"],
                "onlyMainContent": True,
                "maxAge": 0,
                "timeout": 45000,
            },
        },
    },
]


BATCH_TEST = {
    "name": "batch_scrape_three_small_urls",
    "payload": {
        "urls": [
            "https://example.com",
            "https://quotes.toscrape.com/",
            "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        ],
        "formats": ["markdown", "links"],
        "onlyMainContent": True,
        "ignoreInvalidURLs": True,
        "maxAge": 0,
        "timeout": 45000,
    },
}


SEARCH_TEST = {
    "name": "search_example_domain",
    "payload": {
        "query": "Example Domain",
        "limit": 2,
        "timeout": 30000,
        "scrapeOptions": {"formats": ["markdown"], "onlyMainContent": True, "maxAge": 0},
    },
}


ERROR_TESTS = [
    {
        "name": "invalid_url_validation",
        "payload": {"url": "not-a-url", "formats": ["markdown"], "timeout": 10000},
    },
    {
        "name": "target_404_response",
        "payload": {
            "url": "https://example.com/not-found",
            "formats": ["markdown"],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": 10000,
        },
    },
]


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def run_cmd(cmd, cwd=None, timeout=30):
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "returncode": proc.returncode,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "stdout": exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
            "stderr": f"timeout: {exc}",
        }


def safe_filename(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")


def save_json(name, obj):
    path = OUT_DIR / f"{safe_filename(name)}.json"
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def request_json(method, path, payload=None, timeout=90):
    url = path if path.startswith("http://") or path.startswith("https://") else f"{BASE_URL}{path}"
    started = time.perf_counter()
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp_path = Path(tmp.name)
    tmp.close()
    cmd = [
        "curl",
        "-sS",
        "--max-time",
        str(timeout),
        "-o",
        str(tmp_path),
        "-w",
        "%{http_code} %{time_total}",
        "-X",
        method,
        url,
        "-H",
        "Content-Type: application/json",
    ]
    if payload is not None:
        cmd.extend(["--data", json.dumps(payload)])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        raw = tmp_path.read_bytes() if tmp_path.exists() else b""
        parts = proc.stdout.strip().split()
        status_code = None
        curl_time = None
        if len(parts) >= 2:
            try:
                status_code = int(parts[-2])
                curl_time = float(parts[-1])
            except ValueError:
                pass
        elapsed_ms = round((curl_time if curl_time is not None else time.perf_counter() - started) * 1000, 2)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else None
        except Exception:
            parsed = None
        return {
            "ok": proc.returncode == 0 and status_code is not None and 200 <= status_code < 300,
            "status_code": status_code,
            "elapsed_ms": elapsed_ms,
            "bytes": len(raw),
            "json": parsed,
            "raw_sample": raw[:1500].decode("utf-8", "replace"),
            "curl_returncode": proc.returncode,
            "curl_stderr": proc.stderr.strip(),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "status_code": None,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "bytes": 0,
            "error": f"hard timeout after {timeout + 5}s: {exc}",
        }
    finally:
        try:
            tmp_path.unlink()
        except Exception:
            pass


def direct_fetch(target, timeout=30):
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp_path = Path(tmp.name)
    tmp.close()
    cmd = [
        "curl",
        "-L",
        "-sS",
        "--max-time",
        str(timeout),
        "-o",
        str(tmp_path),
        "-w",
        "%{http_code} %{time_total} %{size_download} %{content_type} %{url_effective}",
        target["url"],
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        raw = tmp_path.read_bytes() if tmp_path.exists() else b""
        parts = proc.stdout.strip().split(maxsplit=4)
        status_code = int(parts[0]) if len(parts) >= 1 and parts[0].isdigit() else None
        elapsed_ms = round(float(parts[1]) * 1000, 2) if len(parts) >= 2 else None
        size_download = int(float(parts[2])) if len(parts) >= 3 else len(raw)
        content_type = parts[3] if len(parts) >= 4 else None
        effective_url = parts[4] if len(parts) >= 5 else target["url"]
        return {
            "ok": proc.returncode == 0 and status_code is not None and 200 <= status_code < 400,
            "status_code": status_code,
            "elapsed_ms": elapsed_ms,
            "size_download": size_download,
            "content_type": content_type,
            "effective_url": effective_url,
            "bytes": len(raw),
            "sample": raw[:500].decode("utf-8", "replace"),
            "curl_returncode": proc.returncode,
            "curl_stderr": proc.stderr.strip(),
        }
    except subprocess.TimeoutExpired as exc:
        return {"ok": False, "status_code": None, "error": f"timeout: {exc}", "bytes": 0}
    finally:
        try:
            tmp_path.unlink()
        except Exception:
            pass


def docker_snapshot(label):
    stats_cmd = ["docker", "stats", "--no-stream", "--format", "{{json .}}"]
    ps_cmd = ["docker", "compose", "ps"]
    stats = run_cmd(stats_cmd, timeout=20)
    parsed_stats = []
    if stats["stdout"]:
        for line in stats["stdout"].splitlines():
            try:
                row = json.loads(line)
            except Exception:
                continue
            if "firecrawl-" in row.get("Name", ""):
                parsed_stats.append(row)
    ps = run_cmd(ps_cmd, cwd=FIRECRAWL_DIR if FIRECRAWL_DIR.exists() else None, timeout=20)
    return {"label": label, "captured_at": now_iso(), "stats": parsed_stats, "ps": ps}


def extract_doc(result):
    body = result.get("json") or {}
    doc = body.get("data") or {}
    if isinstance(doc, list):
        doc = doc[0] if doc else {}
    return body, doc if isinstance(doc, dict) else {}


def term_hits(markdown, expected_terms):
    markdown_lower = (markdown or "").lower()
    return [term for term in expected_terms if term.lower() in markdown_lower]


def summarize_scrape(target, result, round_index=None):
    body, doc = extract_doc(result)
    metadata = doc.get("metadata") or {}
    markdown = doc.get("markdown") or ""
    links = doc.get("links") or []
    hits = term_hits(markdown, target.get("expected_terms") or [])
    expected_terms = target.get("expected_terms") or []
    target_status_code = metadata.get("statusCode")
    expected_error = bool(target.get("expected_error"))
    error_signal = bool(
        (isinstance(target_status_code, int) and target_status_code >= 400)
        or (isinstance(result.get("status_code"), int) and result["status_code"] >= 400)
        or body.get("success") is False
        or body.get("error")
    )
    usable = bool(
        not expected_error
        and result.get("ok")
        and body.get("success")
        and len(markdown) > 0
        and (not expected_terms or len(hits) > 0)
    )
    complete_term_match = bool(not expected_terms or len(hits) == len(expected_terms))
    return {
        "name": target["name"],
        "round": round_index,
        "category": target["category"],
        "url": target["url"],
        "http_status": result.get("status_code"),
        "api_success": body.get("success"),
        "usable": usable,
        "complete_term_match": complete_term_match,
        "elapsed_ms": result.get("elapsed_ms"),
        "markdown_chars": len(markdown),
        "links_count": len(links),
        "title": metadata.get("title"),
        "source_url": metadata.get("sourceURL"),
        "target_status_code": target_status_code,
        "expected_error": expected_error,
        "error_signal": error_signal,
        "expected_terms": expected_terms,
        "term_hits": hits,
        "warnings": body.get("warnings") or body.get("warning"),
        "error": body.get("error") or result.get("error") or result.get("curl_stderr"),
        "markdown_sample": markdown[:300],
    }


def percentile(values, p):
    clean = [v for v in values if isinstance(v, (int, float))]
    if not clean:
        return None
    if len(clean) == 1:
        return clean[0]
    values_sorted = sorted(clean)
    index = (len(values_sorted) - 1) * p / 100
    lower = int(index)
    upper = min(lower + 1, len(values_sorted) - 1)
    weight = index - lower
    return round(values_sorted[lower] * (1 - weight) + values_sorted[upper] * weight, 2)


def median(values):
    clean = [v for v in values if isinstance(v, (int, float))]
    return round(statistics.median(clean), 2) if clean else None


def aggregate_scrapes(rows):
    by_target = []
    names = []
    for row in rows:
        if row["name"] not in names:
            names.append(row["name"])
    for name in names:
        group = [row for row in rows if row["name"] == name]
        by_target.append(
            {
                "name": name,
                "category": group[0]["category"],
                "runs": len(group),
                "api_success": sum(1 for row in group if row["api_success"]),
                "usable": sum(1 for row in group if row["usable"]),
                "complete_term_match": sum(1 for row in group if row["complete_term_match"]),
                "p50_ms": percentile([row["elapsed_ms"] for row in group], 50),
                "p95_ms": percentile([row["elapsed_ms"] for row in group], 95),
                "median_markdown_chars": median([row["markdown_chars"] for row in group]),
                "median_links": median([row["links_count"] for row in group]),
                "titles": sorted({row["title"] for row in group if row["title"]}),
                "errors": [row["error"] for row in group if row["error"]],
            }
        )
    return by_target


def summarize_format(test, result):
    body, doc = extract_doc(result)
    return {
        "name": test["name"],
        "url": test["url"],
        "http_status": result.get("status_code"),
        "api_success": body.get("success"),
        "elapsed_ms": result.get("elapsed_ms"),
        "markdown_chars": len(doc.get("markdown") or ""),
        "html_chars": len(doc.get("html") or ""),
        "raw_html_chars": len(doc.get("rawHtml") or ""),
        "links_count": len(doc.get("links") or []),
        "images_count": len(doc.get("images") or []),
        "screenshot_present": bool(doc.get("screenshot")),
        "screenshot_sample": (doc.get("screenshot") or "")[:80],
        "summary_chars": len(doc.get("summary") or ""),
        "json_present": isinstance(doc.get("json"), dict),
        "json_value": doc.get("json"),
        "warnings": body.get("warnings") or body.get("warning"),
        "error": body.get("error") or result.get("error") or result.get("curl_stderr"),
    }


def summarize_map(test, result):
    body = result.get("json") or {}
    links = body.get("links") or []
    return {
        "name": test["name"],
        "style": test["style"],
        "url": test["url"],
        "http_status": result.get("status_code"),
        "api_success": body.get("success"),
        "elapsed_ms": result.get("elapsed_ms"),
        "links_count": len(links),
        "first_links": links[:10],
        "warning": body.get("warning") or body.get("warnings"),
        "error": body.get("error") or result.get("error") or result.get("curl_stderr"),
    }


def poll_job(path, max_polls=30, sleep_s=2):
    polls = []
    final_result = None
    for index in range(1, max_polls + 1):
        time.sleep(sleep_s)
        result = request_json("GET", path, timeout=60)
        body = result.get("json") or {}
        polls.append(
            {
                "poll": index,
                "status_code": result.get("status_code"),
                "elapsed_ms": result.get("elapsed_ms"),
                "status": body.get("status"),
                "completed": body.get("completed"),
                "total": body.get("total"),
                "data_count": len(body.get("data") or []),
                "error_count": len(body.get("errors") or []),
                "creditsUsed": body.get("creditsUsed"),
                "warning": body.get("warning") or body.get("warnings"),
                "error": body.get("error"),
            }
        )
        final_result = result
        if body.get("status") in {"completed", "failed", "cancelled"}:
            break
    return final_result, polls


def summarize_async_job(test_name, start_result, final_result, polls, kind):
    start_body = start_result.get("json") or {}
    final_body = final_result.get("json") or {}
    docs = final_body.get("data") or []
    urls = []
    titles = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        metadata = doc.get("metadata") or {}
        urls.append(metadata.get("sourceURL") or doc.get("url"))
        titles.append(metadata.get("title"))
    return {
        "name": test_name,
        "kind": kind,
        "job_id": start_body.get("id"),
        "start_http_status": start_result.get("status_code"),
        "start_success": start_body.get("success"),
        "final_http_status": final_result.get("status_code") if final_result else None,
        "final_status": final_body.get("status") if final_body else None,
        "completed": final_body.get("completed") if final_body else None,
        "total": final_body.get("total") if final_body else None,
        "data_count": len(docs),
        "error_count": len(final_body.get("errors") or []) if final_body else None,
        "creditsUsed": final_body.get("creditsUsed") if final_body else None,
        "polls": polls,
        "urls": [url for url in urls if url],
        "titles": [title for title in titles if title],
        "warning": final_body.get("warning") or final_body.get("warnings") if final_body else None,
        "error": start_body.get("error") or (final_body.get("error") if final_body else None),
    }


def summarize_search(result):
    body = result.get("json") or {}
    data = body.get("data") or []
    return {
        "name": SEARCH_TEST["name"],
        "http_status": result.get("status_code"),
        "api_success": body.get("success"),
        "elapsed_ms": result.get("elapsed_ms"),
        "data_count": len(data) if isinstance(data, list) else 0,
        "warning": body.get("warning") or body.get("warnings"),
        "error": body.get("error") or result.get("error") or result.get("curl_stderr"),
        "sample": data[:2] if isinstance(data, list) else body,
    }


def summarize_error_test(test, result):
    body = result.get("json") or {}
    doc = body.get("data") or {}
    markdown = doc.get("markdown") if isinstance(doc, dict) else None
    return {
        "name": test["name"],
        "http_status": result.get("status_code"),
        "http_ok": result.get("ok"),
        "api_success": body.get("success"),
        "elapsed_ms": result.get("elapsed_ms"),
        "markdown_chars": len(markdown or ""),
        "target_status_code": (doc.get("metadata") or {}).get("statusCode") if isinstance(doc, dict) else None,
        "warning": body.get("warning") or body.get("warnings"),
        "error": body.get("error") or result.get("error") or result.get("curl_stderr"),
        "raw_sample": result.get("raw_sample"),
    }


def write_report(report):
    summary = report["summary"]
    lines = [
        "# Firecrawl Self-Hosted Authority Benchmark",
        "",
        f"- Run ID: `{report['run_id']}`",
        f"- Base URL: `{report['base_url']}`",
        f"- Started at: `{report['started_at']}`",
        f"- Completed at: `{report['completed_at']}`",
        "",
        "## Method Notes",
        "",
        "- Self-hosted Firecrawl was tested locally, not the hosted Firecrawl cloud.",
        "- Repeated scrape tests used `maxAge=0` to avoid cache-skewed latency.",
        "- `api_success` means Firecrawl returned a successful API response. `usable` means the response also contained non-empty Markdown and at least one expected term when terms were defined.",
        "- No proxy, captcha-solving service, or OpenAI-compatible LLM key was configured.",
        "- The test set uses public documentation and purpose-built scraping practice sites at low volume.",
        "",
        "## Executive Summary",
        "",
        f"- Direct fetch reachability: `{summary['direct_fetch_ok']}/{summary['direct_fetch_total']}`",
        f"- Repeated scrape usable rate: `{summary['scrape_usable']}/{summary['scrape_attempts']}`",
        f"- Repeated scrape API success rate: `{summary['scrape_api_success']}/{summary['scrape_attempts']}`",
        f"- Repeated scrape p50 latency: `{summary['scrape_p50_ms']} ms`",
        f"- Repeated scrape p95 latency: `{summary['scrape_p95_ms']} ms`",
        f"- Format capability tests with usable field output: `{summary['format_usable']}/{summary['format_total']}`",
        f"- Map tests with returned links: `{summary['map_with_links']}/{summary['map_total']}`",
        f"- Crawl jobs completed: `{summary['crawl_completed']}/{summary['crawl_total']}`",
        f"- Batch scrape jobs completed: `{summary['batch_completed']}/{summary['batch_total']}`",
        f"- Search returned data: `{summary['search_with_data']}/{summary['search_total']}`",
        f"- Error handling tests with explicit non-success signal: `{summary['error_tests_explicit']}/{summary['error_tests_total']}`",
        "",
        "## Repeated Scrape Tests",
        "",
        "| Target | Category | Runs | API success | Usable | Term match | p50 ms | p95 ms | Median chars | Median links |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["scrape_aggregate"]:
        lines.append(
            f"| {row['name']} | {row['category']} | {row['runs']} | {row['api_success']} | "
            f"{row['usable']} | {row['complete_term_match']} | {row['p50_ms']} | {row['p95_ms']} | "
            f"{row['median_markdown_chars']} | {row['median_links']} |"
        )
    lines.extend(
        [
            "",
            "## Edge Scrape Tests",
            "",
            "| Target | Category | HTTP | Target status | API success | Error signal | Usable | Time ms | Markdown chars | Error / warning |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in report["edge_scrape"]:
        note = row.get("error") or row.get("warnings") or ""
        lines.append(
            f"| {row['name']} | {row['category']} | {row['http_status']} | {row['target_status_code']} | "
            f"{row['api_success']} | {row['error_signal']} | {row['usable']} | {row['elapsed_ms']} | "
            f"{row['markdown_chars']} | {str(note)[:160]} |"
        )
    lines.extend(
        [
            "",
            "## Format Capability Tests",
            "",
            "| Test | HTTP | Success | Time ms | Markdown | HTML | rawHTML | Links | Images | Screenshot | Summary | JSON | Error / warning |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in report["formats"]:
        note = row.get("error") or row.get("warnings") or ""
        lines.append(
            f"| {row['name']} | {row['http_status']} | {row['api_success']} | {row['elapsed_ms']} | "
            f"{row['markdown_chars']} | {row['html_chars']} | {row['raw_html_chars']} | {row['links_count']} | "
            f"{row['images_count']} | {row['screenshot_present']} | {row['summary_chars']} | "
            f"{row['json_present']} | {str(note)[:160]} |"
        )
    lines.extend(
        [
            "",
            "## Map Tests",
            "",
            "| Test | Payload style | HTTP | Success | Time ms | Links | Warning / error |",
            "|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in report["map"]:
        note = row.get("error") or row.get("warning") or ""
        lines.append(
            f"| {row['name']} | {row['style']} | {row['http_status']} | {row['api_success']} | "
            f"{row['elapsed_ms']} | {row['links_count']} | {str(note)[:160]} |"
        )
    lines.extend(
        [
            "",
            "## Crawl And Batch Jobs",
            "",
            "| Job | Kind | Start success | Final status | Completed | Total | Data count | Errors | Credits |",
            "|---|---|---:|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in report["crawl"] + report["batch"]:
        lines.append(
            f"| {row['name']} | {row['kind']} | {row['start_success']} | {row['final_status']} | "
            f"{row['completed']} | {row['total']} | {row['data_count']} | {row['error_count']} | {row['creditsUsed']} |"
        )
    lines.extend(
        [
            "",
            "## Search And Error Handling",
            "",
            "| Test | HTTP | Success | Data / Markdown | Time ms | Error / warning |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    search = report["search"]
    lines.append(
        f"| {search['name']} | {search['http_status']} | {search['api_success']} | "
        f"{search['data_count']} | {search['elapsed_ms']} | {str(search.get('error') or search.get('warning') or '')[:160]} |"
    )
    for row in report["errors"]:
        lines.append(
            f"| {row['name']} | {row['http_status']} | {row['api_success']} | "
            f"{row['markdown_chars']} | {row['elapsed_ms']} | {str(row.get('error') or row.get('warning') or '')[:160]} |"
        )
    lines.extend(
        [
            "",
            "## Resource Snapshot",
            "",
            "| Moment | Container | CPU | Memory | Memory % |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for snapshot in report["docker"]:
        for row in snapshot.get("stats") or []:
            lines.append(
                f"| {snapshot['label']} | {row.get('Name')} | {row.get('CPUPerc')} | "
                f"{row.get('MemUsage')} | {row.get('MemPerc')} |"
            )
    lines.extend(
        [
            "",
            "## Raw Output",
            "",
            f"- Raw JSON: `{(OUT_DIR / 'benchmark.json').relative_to(REPO_ROOT)}`",
            f"- Individual response files: `{OUT_DIR.relative_to(REPO_ROOT)}`",
        ]
    )
    path = OUT_DIR / "report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return str(path)


def main():
    report = {
        "run_id": RUN_ID,
        "base_url": BASE_URL,
        "started_at": now_iso(),
        "docker": [],
        "direct_fetch": [],
        "scrape_runs": [],
        "scrape_aggregate": [],
        "edge_scrape": [],
        "formats": [],
        "map": [],
        "crawl": [],
        "batch": [],
        "search": {},
        "errors": [],
    }

    health = request_json("GET", "/", timeout=10)
    save_json("health", health)
    report["health"] = health
    report["docker"].append(docker_snapshot("before"))

    all_direct_targets = TARGETS + EDGE_TARGETS
    for target in all_direct_targets:
        result = direct_fetch(target, timeout=30)
        row = {"target": target, "result": result}
        save_json(f"direct_fetch_{target['name']}", row)
        report["direct_fetch"].append(row)

    for round_index in range(1, 4):
        for target in TARGETS:
            payload = {
                "url": target["url"],
                "formats": ["markdown", "links"],
                "onlyMainContent": True,
                "maxAge": 0,
                "timeout": 45000,
            }
            result = request_json("POST", "/v2/scrape", payload=payload, timeout=55)
            save_json(
                f"scrape_round_{round_index}_{target['name']}",
                {"target": target, "round": round_index, "payload": payload, "result": result},
            )
            report["scrape_runs"].append(summarize_scrape(target, result, round_index))
            time.sleep(0.4)

    report["scrape_aggregate"] = aggregate_scrapes(report["scrape_runs"])

    for target in EDGE_TARGETS:
        payload = {
            "url": target["url"],
            "formats": ["markdown", "links"],
            "onlyMainContent": True,
            "maxAge": 0,
            "timeout": target.get("timeout_ms", 45000),
        }
        request_timeout_s = max(10, int(target.get("timeout_ms", 45000) / 1000) + 10)
        result = request_json("POST", "/v2/scrape", payload=payload, timeout=request_timeout_s)
        save_json(f"edge_scrape_{target['name']}", {"target": target, "payload": payload, "result": result})
        report["edge_scrape"].append(summarize_scrape(target, result))
        time.sleep(0.4)

    report["docker"].append(docker_snapshot("after_repeated_scrape"))

    for test in FORMAT_TESTS:
        payload = {"url": test["url"], **test["payload"]}
        result = request_json("POST", "/v2/scrape", payload=payload, timeout=60)
        save_json(f"format_{test['name']}", {"test": test, "payload": payload, "result": result})
        report["formats"].append(summarize_format(test, result))
        time.sleep(0.4)

    for test in MAP_TESTS:
        payload = {"url": test["url"], **test["payload"]}
        result = request_json("POST", "/v2/map", payload=payload, timeout=45)
        save_json(f"map_{test['name']}", {"test": test, "payload": payload, "result": result})
        report["map"].append(summarize_map(test, result))
        time.sleep(0.4)

    for test in CRAWL_TESTS:
        payload = {"url": test["url"], **test["payload"]}
        start_result = request_json("POST", "/v2/crawl", payload=payload, timeout=45)
        start_body = start_result.get("json") or {}
        final_result = start_result
        polls = []
        if start_body.get("id"):
            final_result, polls = poll_job(f"/v2/crawl/{start_body['id']}", max_polls=30, sleep_s=2)
        save_json(
            f"crawl_{test['name']}",
            {"test": test, "payload": payload, "start_result": start_result, "final_result": final_result, "polls": polls},
        )
        report["crawl"].append(summarize_async_job(test["name"], start_result, final_result, polls, "crawl"))

    batch_payload = BATCH_TEST["payload"]
    batch_start = request_json("POST", "/v2/batch/scrape", payload=batch_payload, timeout=45)
    batch_body = batch_start.get("json") or {}
    batch_final = batch_start
    batch_polls = []
    if batch_body.get("id"):
        batch_final, batch_polls = poll_job(f"/v2/batch/scrape/{batch_body['id']}", max_polls=30, sleep_s=2)
    save_json(
        f"batch_{BATCH_TEST['name']}",
        {"test": BATCH_TEST, "payload": batch_payload, "start_result": batch_start, "final_result": batch_final, "polls": batch_polls},
    )
    report["batch"].append(summarize_async_job(BATCH_TEST["name"], batch_start, batch_final, batch_polls, "batch"))

    search_result = request_json("POST", "/v2/search", payload=SEARCH_TEST["payload"], timeout=50)
    save_json(f"search_{SEARCH_TEST['name']}", {"test": SEARCH_TEST, "result": search_result})
    report["search"] = summarize_search(search_result)

    for test in ERROR_TESTS:
        result = request_json("POST", "/v2/scrape", payload=test["payload"], timeout=20)
        save_json(f"error_{test['name']}", {"test": test, "result": result})
        report["errors"].append(summarize_error_test(test, result))

    report["docker"].append(docker_snapshot("after_all_tests"))

    scrape_latencies = [row["elapsed_ms"] for row in report["scrape_runs"] if row.get("elapsed_ms") is not None]
    format_usable = sum(
        1
        for row in report["formats"]
        if row.get("api_success")
        and (
            row.get("markdown_chars", 0) > 0
            or row.get("html_chars", 0) > 0
            or row.get("raw_html_chars", 0) > 0
            or row.get("links_count", 0) > 0
            or row.get("images_count", 0) > 0
            or row.get("screenshot_present")
            or row.get("summary_chars", 0) > 0
            or row.get("json_present")
        )
    )
    explicit_error_tests = sum(
        1
        for row in report["errors"]
        if (row.get("http_status") and row["http_status"] >= 400)
        or (row.get("target_status_code") and row["target_status_code"] >= 400)
        or row.get("api_success") is False
        or row.get("error")
    )
    report["summary"] = {
        "direct_fetch_total": len(report["direct_fetch"]),
        "direct_fetch_ok": sum(1 for row in report["direct_fetch"] if row["result"].get("ok")),
        "scrape_attempts": len(report["scrape_runs"]),
        "scrape_api_success": sum(1 for row in report["scrape_runs"] if row.get("api_success")),
        "scrape_usable": sum(1 for row in report["scrape_runs"] if row.get("usable")),
        "scrape_p50_ms": percentile(scrape_latencies, 50),
        "scrape_p95_ms": percentile(scrape_latencies, 95),
        "format_total": len(report["formats"]),
        "format_usable": format_usable,
        "map_total": len(report["map"]),
        "map_with_links": sum(1 for row in report["map"] if row.get("links_count", 0) > 0),
        "crawl_total": len(report["crawl"]),
        "crawl_completed": sum(1 for row in report["crawl"] if row.get("final_status") == "completed"),
        "batch_total": len(report["batch"]),
        "batch_completed": sum(1 for row in report["batch"] if row.get("final_status") == "completed"),
        "search_total": 1,
        "search_with_data": 1 if report["search"].get("data_count", 0) > 0 else 0,
        "error_tests_total": len(report["errors"]),
        "error_tests_explicit": explicit_error_tests,
    }
    report["completed_at"] = now_iso()

    benchmark_path = OUT_DIR / "benchmark.json"
    benchmark_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path = write_report(report)
    print(json.dumps({"out_dir": str(OUT_DIR), "benchmark": str(benchmark_path), "report": report_path}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
