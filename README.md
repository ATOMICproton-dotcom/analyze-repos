# Analyze GitHub repositories

This Python CLI discovers repositories through GitHub's repository search API, records useful metadata, and can add concise summaries through any OpenAI-compatible chat-completions endpoint.

GitHub does not provide a practical, unbounded API request for every repository on the site. Use a search query and an explicit `--limit` (maximum 1,000, matching GitHub's search cap). An authenticated `GITHUB_TOKEN` gives higher GitHub API limits.

## Usage

Metadata-only analysis needs Python 3.10+ and no dependencies:

```bash
export GITHUB_TOKEN=github_pat_... # optional, recommended
python analyze_repos.py --query 'language:python stars:>100' --limit 50
```

AI summaries use the OpenAI API by default:

```bash
export OPENAI_API_KEY=...
python analyze_repos.py --query 'topic:machine-learning' --limit 10 --ai
```

The output is written to `repository-reports.json`. For another OpenAI-compatible provider, set `AI_ENDPOINT` and `AI_MODEL` before using `--ai`.
