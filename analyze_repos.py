#!/usr/bin/env python3
"""Discover GitHub repositories and optionally summarize them with an AI API."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


GITHUB_API = "https://api.github.com"


@dataclass
class RepositoryReport:
    full_name: str
    url: str
    description: str | None
    language: str | None
    stars: int
    forks: int
    open_issues: int
    archived: bool
    license: str | None
    ai_summary: str | None = None
    ai_error: str | None = None


class ApiError(RuntimeError):
    """Raised when a remote API request cannot be completed."""


def request_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "analyze-repos/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode() if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(url, headers=headers, data=data, method="POST" if data else "GET"), timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        detail = error.read().decode(errors="replace")
        raise ApiError(f"HTTP {error.code} from {url}: {detail[:300]}") from error
    except URLError as error:
        raise ApiError(f"Could not reach {url}: {error.reason}") from error


def discover_repositories(query: str, limit: int, token: str | None) -> list[dict[str, Any]]:
    """Search repositories, stopping at the requested limit and API's 1,000-result cap."""
    repositories: list[dict[str, Any]] = []
    page = 1
    while len(repositories) < limit and page <= 10:
        params = urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": min(100, limit - len(repositories)), "page": page})
        result = request_json(f"{GITHUB_API}/search/repositories?{params}", token)
        batch = result.get("items", [])
        if not batch:
            break
        repositories.extend(batch)
        page += 1
        if len(batch) < 100:
            break
        time.sleep(0.2)
    return repositories[:limit]


def to_report(repository: dict[str, Any]) -> RepositoryReport:
    license_data = repository.get("license") or {}
    return RepositoryReport(
        full_name=repository["full_name"],
        url=repository["html_url"],
        description=repository.get("description"),
        language=repository.get("language"),
        stars=repository.get("stargazers_count", 0),
        forks=repository.get("forks_count", 0),
        open_issues=repository.get("open_issues_count", 0),
        archived=repository.get("archived", False),
        license=license_data.get("spdx_id") or license_data.get("name"),
    )


def summarize_with_ai(report: RepositoryReport, endpoint: str, model: str, api_key: str) -> str:
    prompt = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": "Summarize GitHub repository metadata in 2 concise sentences. Mention likely purpose and one notable signal. Do not invent facts."},
            {"role": "user", "content": json.dumps(asdict(report), indent=2)},
        ],
    }
    result = request_json(endpoint, payload=prompt, token=api_key)
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as error:
        raise ApiError("AI response did not have the expected chat-completions shape") from error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze GitHub repositories with optional AI summaries.")
    parser.add_argument("--query", default="stars:>0", help="GitHub repository search query (default: stars:>0)")
    parser.add_argument("--all", action="store_true", help="Explain why a complete GitHub-wide scan is unavailable")
    parser.add_argument("--limit", type=int, default=25, help="Maximum repositories to analyze (default: 25)")
    parser.add_argument("--output", type=Path, default=Path("repository-reports.json"), help="JSON output path")
    parser.add_argument("--ai", action="store_true", help="Generate summaries using an OpenAI-compatible API")
    parser.add_argument("--ai-endpoint", default=os.getenv("AI_ENDPOINT", "https://api.openai.com/v1/chat/completions"))
    parser.add_argument("--ai-model", default=os.getenv("AI_MODEL", "gpt-4o-mini"))
    args = parser.parse_args()
    if args.all:
        parser.error("GitHub does not expose a complete public repository listing; use --query and --limit for a bounded scan")
    if args.limit < 1 or args.limit > 1000:
        parser.error("--limit must be between 1 and 1000")
    if args.ai and not os.getenv("OPENAI_API_KEY"):
        parser.error("--ai requires OPENAI_API_KEY (or omit --ai for metadata-only analysis)")
    return args


def main() -> int:
    args = parse_args()
    token = os.getenv("GITHUB_TOKEN")
    try:
        repositories = discover_repositories(args.query, args.limit, token)
        reports = [to_report(repository) for repository in repositories]
        for index, report in enumerate(reports, start=1):
            print(f"[{index}/{len(reports)}] {report.full_name}")
            if args.ai:
                try:
                    report.ai_summary = summarize_with_ai(report, args.ai_endpoint, args.ai_model, os.environ["OPENAI_API_KEY"])
                except ApiError as error:
                    report.ai_error = str(error)
                    print(f"  AI error: {error}", file=sys.stderr)
                time.sleep(0.2)
        args.output.write_text(json.dumps([asdict(report) for report in reports], indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {len(reports)} reports to {args.output}")
    except ApiError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())