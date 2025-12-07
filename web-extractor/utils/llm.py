"""
Abstract LLM interface with an optional OpenAI adapter.

If an OpenAI API key is present in the environment (OPENAI_API_KEY), the class will call OpenAI's ChatCompletion
endpoint to attempt to produce JSON output. Otherwise it falls back to a safe placeholder skeleton (same as before).

This keeps the repository runnable in test mode without secrets while providing a straightforward opt-in path.
"""
import json
import os
from typing import Dict, Optional

try:
    import openai
except Exception:
    openai = None


class AbstractLLM:
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.provider = self.config.get('llm', {}).get('provider')
        # If OPENAI_API_KEY present and openai package available, enable OpenAI provider
        self.openai_key = os.environ.get('OPENAI_API_KEY')
        if self.openai_key and openai:
            openai.api_key = self.openai_key

    def _placeholder_result(self) -> Dict:
        # same skeleton as original placeholder
        return {
            "snapshot": {
                "name": None,
                "verified": False,
                "primary_category": None,
                "subcategories": [],
                "one_liner": None,
                "cta_links": {"visit_site": None, "try_demo": None}
            },
            "core_details": {
                "official_url": None,
                "pricing_model": None,
                "platforms": [],
                "release_date": None,
                "last_update": None,
                "languages_supported": [],
                "compliance": []
            },
            "feature_matrix": [],
            "pros": [],
            "cons": [],
            "ideal_use_cases": [],
            "ux_media": {
                "screenshots": [],
                "video_demo_url": None
            },
            "ratings_reviews": {},
            "comparative_insights": {},
            "integrations_workflows": [],
            "compliance_security": {},
            "changelog_roadmap": {},
            "owner_stats": {}
        }

    def generate_json(self, prompt_text: str, schema: Dict) -> Dict:
        """
        Try to produce JSON using a configured provider. If OpenAI is available and a key is present, use it.
        Otherwise return the placeholder skeleton.

        Note: This is a convenience helper for small projects. For production usage you should:
          - use a stricter system prompt that forces STRICT JSON
          - validate and sanitize the returned text before json.loads
          - add retries, rate limiting and error handling
        """
        # If OpenAI configured and available, attempt a ChatCompletion call
        if self.openai_key and openai:
            try:
                system = (
                    "You are a JSON-only responder. Given a prompt and deterministic fields, return a single valid JSON object"
                )
                # Use conservative parameters
                resp = openai.ChatCompletion.create(
                    model=self.config.get('llm', {}).get('model', 'gpt-4o-mini') if self.config else 'gpt-4o-mini',
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt_text}
                    ],
                    temperature=self.config.get('llm', {}).get('temperature', 0),
                    max_tokens=self.config.get('llm', {}).get('max_tokens', 1500)
                )
                text = resp.choices[0].message.content
                # Try to extract JSON from the response
                try:
                    return json.loads(text)
                except Exception:
                    # Attempt to find a JSON block inside the text
                    import re

                    m = re.search(r"(\{[\s\S]*\})", text)
                    if m:
                        try:
                            return json.loads(m.group(1))
                        except Exception:
                            return self._placeholder_result()
                    return self._placeholder_result()
            except Exception:
                return self._placeholder_result()
        # Fallback: return placeholder
        return self._placeholder_result()
