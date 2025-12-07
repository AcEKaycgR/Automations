#!/usr/bin/env python
"""Simple CLI: ask a question about a URL using the crawler + LLM adapter."""
import argparse
from utils.llm import AbstractLLM


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--question', required=True)
    args = parser.parse_args()

    # lightweight config
    cfg = {}

    # Inline import to avoid Playwright overhead when not needed
    from webapp import run_crawler_sync
    content, visible_text = run_crawler_sync(cfg, args.url)

    from utils.enrich_sites import deterministic_extract
    det = deterministic_extract(content or '')

    llm = AbstractLLM(cfg)
    prompt = f"URL: {args.url}\nQUESTION: {args.question}\nDETERMINISTIC:{det}\nVISIBLE:\n{(visible_text or '')[:20000]}"
    result = llm.generate_json(prompt, {})
    # print a best-effort answer
    ans = result.get('snapshot', {}).get('one_liner') if isinstance(result, dict) else None
    if not ans:
        ans = (visible_text or '')[:1000]
    print('\n--- ANSWER ---\n')
    print(ans)


if __name__ == '__main__':
    main()
