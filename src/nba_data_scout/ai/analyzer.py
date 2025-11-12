"""AI analyzer for event log analysis using Ollama."""

import json
from typing import Any, Dict, List

import ollama  # pylint: disable=import-error

from nba_data_scout.ai import prompts


class EventAnalyzer:
    """Analyzes event log data using local LLM via Ollama.

    Uses Ollama to analyze discovered data sources and provide insights:
    - Categorize __NEXT_DATA__ blocks
    - Classify API endpoints
    - Suggest URL filter patterns
    - Summarize discoveries
    """

    def __init__(
        self,
        model: str = "llama3.2:3b",
        host: str = "http://ollama:11434",
        temperature: float = 0.1,
    ):
        """Initialize the analyzer.

        Args:
            model: Ollama model to use (default: llama3.2:3b)
            host: Ollama API host (default: http://ollama:11434)
            temperature: LLM temperature for consistency (default: 0.1)
        """
        self.model = model
        self.host = host
        self.temperature = temperature
        self.client = ollama.Client(host=host)

    def _generate(self, prompt: str) -> str:
        """Generate completion from Ollama.

        Args:
            prompt: Prompt to send to the model

        Returns:
            Generated text response
        """
        response = self.client.generate(
            model=self.model,
            prompt=prompt,
            options={"temperature": self.temperature},
        )
        return response["response"]

    def _generate_json(self, prompt: str) -> Dict[str, Any]:
        """Generate JSON completion from Ollama.

        Args:
            prompt: Prompt to send to the model

        Returns:
            Parsed JSON response

        Raises:
            ValueError: If response is not valid JSON
        """
        response_text = self._generate(prompt)

        # Extract JSON from response (LLM might add extra text)
        try:
            # Try to parse the whole response first
            return json.loads(response_text)
        except json.JSONDecodeError as exc:
            # Try to find JSON object in response
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if 0 <= start < end:
                json_text = response_text[start:end]
                return json.loads(json_text)
            raise ValueError(
                f"Could not parse JSON from response: {response_text}"
            ) from exc

    def categorize_next_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Categorize a __NEXT_DATA__ block.

        Args:
            data: __NEXT_DATA__ JSON object

        Returns:
            {
                "category": str,
                "confidence": float,
                "description": str,
                "key_fields": List[str]
            }
        """
        # Truncate data if too large (keep first 2000 chars of JSON)
        data_str = json.dumps(data, indent=2)
        if len(data_str) > 2000:
            data_str = data_str[:2000] + "\n... (truncated)"

        prompt = prompts.CATEGORIZE_NEXT_DATA.format(data=data_str)
        return self._generate_json(prompt)

    def categorize_api(self, url: str) -> Dict[str, Any]:
        """Categorize an API endpoint URL.

        Args:
            url: API endpoint URL

        Returns:
            {
                "category": str,
                "confidence": float,
                "description": str,
                "parameters": List[str]
            }
        """
        prompt = prompts.CATEGORIZE_API.format(url=url)
        return self._generate_json(prompt)

    def suggest_filters(self, urls: List[str]) -> Dict[str, Any]:
        """Suggest URL filter patterns based on discovered URLs.

        Args:
            urls: List of discovered URLs

        Returns:
            {
                "patterns": List[{"pattern": str, "reason": str}]
            }
        """
        # Limit to 50 URLs for analysis
        sample_urls = urls[:50] if len(urls) > 50 else urls
        urls_str = "\n".join(sample_urls)

        prompt = prompts.SUGGEST_FILTERS.format(urls=urls_str)
        return self._generate_json(prompt)

    def summarize_discoveries(
        self, stats: Dict[str, int], sample_urls: List[str]
    ) -> Dict[str, Any]:
        """Summarize crawl discoveries.

        Args:
            stats: Dictionary of statistics (e.g., {"total_urls": 100, "apis": 25})
            sample_urls: Sample of discovered URLs

        Returns:
            {
                "total_urls": int,
                "total_apis": int,
                "key_findings": List[str],
                "recommended_next_steps": List[str]
            }
        """
        stats_str = json.dumps(stats, indent=2)
        urls_str = "\n".join(sample_urls[:20])  # Limit to 20 URLs

        prompt = prompts.SUMMARIZE_DISCOVERIES.format(
            stats=stats_str, sample_urls=urls_str
        )
        return self._generate_json(prompt)

    def check_connection(self) -> bool:
        """Check if Ollama is accessible.

        Returns:
            True if Ollama is accessible, False otherwise
        """
        try:
            self.client.list()
            return True
        except Exception:  # pylint: disable=broad-except
            return False

    def pull_model(self) -> None:
        """Pull the configured model from Ollama.

        This downloads the model if not already available.
        """
        self.client.pull(self.model)
