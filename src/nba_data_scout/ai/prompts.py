"""Prompt templates for AI analysis tasks."""

CATEGORIZE_NEXT_DATA = """
You are analyzing data discovered from NBA.com's __NEXT_DATA__ blocks.

Given this JSON data, identify what type of NBA data it contains.
Respond with ONLY a JSON object with these fields:
- category: one of ["player_stats", "game_data", "team_info", "schedule",
  "standings", "roster", "other"]
- confidence: number from 0.0 to 1.0 indicating your confidence
- description: brief 1-sentence description of what this data contains
- key_fields: list of the most important field names in this data

Data to analyze:
{data}

Response (JSON only):"""


CATEGORIZE_API = """
You are analyzing API endpoints discovered from NBA.com.

Given this URL, identify what type of NBA data API it likely provides.
Respond with ONLY a JSON object with these fields:
- category: one of ["player", "game", "team", "schedule", "stats",
  "media", "static", "other"]
- confidence: number from 0.0 to 1.0 indicating your confidence
- description: brief 1-sentence description of what this API likely returns
- parameters: list of likely URL parameters this API accepts (if any)

URL to analyze:
{url}

Response (JSON only):"""


SUGGEST_FILTERS = """
You are helping configure a web crawler for NBA.com.

Given these discovered URLs, suggest URL patterns that should be FILTERED
OUT (rejected) because they are:
- Duplicate content (same data, different URL)
- Non-data pages (marketing, legal, help pages)
- User-specific or session-specific URLs
- CDN/static assets we don't need

Respond with ONLY a JSON object with this field:
- patterns: list of regex patterns to filter, each with a brief reason

URLs discovered:
{urls}

Response (JSON only):"""


SUMMARIZE_DISCOVERIES = """
You are summarizing what was discovered during a web crawl of NBA.com.

Given these statistics and sample URLs, create a brief summary of what was
found. Respond with ONLY a JSON object with these fields:
- total_urls: number of unique URLs discovered
- total_apis: number of API endpoints discovered
- key_findings: list of 3-5 most important discoveries (strings)
- recommended_next_steps: list of 2-3 recommended actions (strings)

Statistics:
{stats}

Sample URLs:
{sample_urls}

Response (JSON only):"""
