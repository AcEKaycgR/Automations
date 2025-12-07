'''
Consumes the discovered_sites CSV and runs a Playwright-driven enrichment per site:
- screenshots
- deterministic scraping
- LLM-assisted JSON fill (via utils.llm.AbstractLLM)
- per-site folder with data.json
- final enriched_listings.xlsx + JSONL
'''
import argparse
import pandas as pd
from pathlib import Path
import json
import time
import datetime
from urllib.parse import urlparse
from utils.crawler import Crawler
from utils.llm import AbstractLLM
from utils.persistence import RunState
from utils.validators import validate_listing
import yaml


def deterministic_extract(html_text):
    # simple heuristics: title, meta description, headings
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html_text, 'html.parser')
    title = s.title.string if s.title else None
    meta = s.find('meta', attrs={'name':'description'})
    desc = meta['content'] if meta and meta.get('content') else None
    h1 = s.find('h1')
    h1t = h1.get_text().strip() if h1 else None
    return {'title': title, 'meta_description': desc, 'h1': h1t}


def enrich_row(row, crawler, llm, out_base):
    url = row['official_url']
    domain = urlparse(url).netloc.replace(':','_')
    domain_folder = Path(out_base) / domain
    domain_folder.mkdir(parents=True, exist_ok=True)
    start = time.time()
    content, visible_text, screenshots, video_links = None, None, [], []
    try:
        content, visible_text, screenshots, video_links = asyncio_run(
            crawler.browse_and_capture(url, domain_folder, None)
        )
    except Exception as e:
        print('browse error', e)
    det = deterministic_extract(content or '')
    prompt = (
        f"URL: {url}\n\nDETERMINISTIC:{json.dumps(det)}\n\nVISIBLE:\n{(visible_text or '')[:20000]}"
        + f"\n\nSCREENSHOTS:{json.dumps(screenshots)}"
        + f"\n\nVIDEOS:{json.dumps(video_links)}"
    )
    model_result = llm.generate_json(prompt, {})
    # validate
    ok, err = validate_listing(model_result)
    if not ok:
        # re-prompt once
        model_result = llm.generate_json(prompt + f"\n\nPrevious validation error: {err}", {})
    # write data.json
    with open(domain_folder / 'data.json', 'w') as f:
        json.dump(model_result, f, indent=2)
    elapsed = time.time() - start
    flat = {
        'official_url': url,
        'domain_folder': str(domain_folder),
        'scrape_time_s': elapsed,
        'llm_valid': ok,
        'screenshots': screenshots,
        'videos': video_links
    }
    return flat


def asyncio_run(coro):
    import asyncio
    return asyncio.get_event_loop().run_until_complete(coro)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed')
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--output', default='./output-run')
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()

    df = pd.read_csv(args.seed)
    # load YAML config
    cfg = {}
    try:
        with open(args.config) as f:
            cfg = yaml.safe_load(f) or {}
    except Exception:
        cfg = {}
    out_base = Path(args.output)
    ts = datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    run_dir = out_base / ts
    run_dir.mkdir(parents=True, exist_ok=True)

    crawler = Crawler(cfg, run_dir)
    llm = AbstractLLM(cfg)
    results = []
    for _, row in df.iterrows():
        try:
            flat = enrich_row(row, crawler, llm, run_dir)
            results.append(flat)
        except Exception as e:
            print('error', e)
    # write enriched_listings
    pd.DataFrame(results).to_csv(run_dir / 'enriched_listings.csv', index=False)
    pd.DataFrame(results).to_excel(run_dir / 'enriched_listings.xlsx', index=False)
    # write JSONL
    with open(run_dir / 'enriched_listings.jsonl', 'w') as f:
        for r in results:
            f.write(json.dumps(r) + '\n')
    print('Finished. Outputs in', run_dir)

if __name__ == '__main__':
    main()
