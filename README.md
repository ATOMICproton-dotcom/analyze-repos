# Analyze GitHub repositories

This Python CLI discovers repositories through GitHub's repository search API, records useful metadata, and can add concise summaries through any OpenAI-compatible chat-completions endpoint.

GitHub does not provide a complete public API listing of every repository on the site. Search results are capped at 1,000 per query, and API rate limits make a full global scan impractical. The program therefore requires a query and a bounded limit; this is the honest behavior for all users rather than silently returning an incomplete “all repositories” result. An authenticated `GITHUB_TOKEN` gives higher GitHub API limits.

## Usage

Metadata-only analysis needs Python 3.10+ and no dependencies:

```bash
export GITHUB_TOKEN=github_pat_... # optional, recommended
python analyze_repos.py --query 'language:python stars:>100' --limit 50
```

The default query is `stars:>0`; include `stars:0` or another GitHub search filter when you need different coverage. The reserved `--all` option reports the platform limitation and exits without making a misleading partial scan.

AI summaries use the OpenAI API by default:

```bash
export OPENAI_API_KEY=...
python analyze_repos.py --query 'topic:machine-learning' --limit 10 --ai
```

The output is written to `repository-reports.json`. For another OpenAI-compatible provider, set `AI_ENDPOINT` and `AI_MODEL` before using `--ai`.
