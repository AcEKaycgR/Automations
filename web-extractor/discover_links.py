'''
Discovers links starting from a GitHub repo, a website, a CSV/text list, or 'find N' instruction.
Produces discovered_sites.xlsx/CSV in output folder.
'''
import argparse
import pandas as pd
import requests
from bs4 import BeautifulSoup
import tldextract
import re
import csv
import datetime
from pathlib import Path
from utils.persistence import RunState

COMMON_GITHUB_RAW_PREFIX = 'https://raw.githubusercontent.com/'


def normalize_url(u):
    u = u.strip()
    if not u:
        return None
    if u.startswith('//'):
        u = 'https:' + u
    if not re.match(r'^https?://', u):
        u = 'http://' + u
    return u.rstrip('/')


def extract_links_from_html(html, base_url=None):
    soup = BeautifulSoup(html, 'html.parser')
    links = set()
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.startswith('#'):
            continue
        if base_url and href.startswith('/'):
            href = base_url.rstrip('/') + href
        links.add(href)
    return links


def discover_from_github(repo_url):
    # Look for README, wiki, issues/discussions links
    discovered = set()
    resp = requests.get(repo_url)
    if resp.status_code == 200:
        # parse for links
        discovered |= set(extract_links_from_html(resp.text, base_url=repo_url))
    # try raw README
    if repo_url.endswith('/'):
        repo_url = repo_url[:-1]
    raw_readme = repo_url.replace('github.com', 'raw.githubusercontent.com') + '/master/README.md'
    r2 = requests.get(raw_readme)
    if r2.status_code == 200:
        text = r2.text
        for m in re.findall(r'\bhttps?://[^)\s]+', text):
            discovered.add(m)
    return discovered


def discover_from_website(site_url):
    discovered = set()
    try:
        r = requests.get(site_url, timeout=10)
        if r.status_code == 200:
            discovered |= set(extract_links_from_html(r.text, base_url=site_url))
            # try sitemap
            sitemap = urljoin(site_url, '/sitemap.xml')
            s = requests.get(sitemap, timeout=5)
            if s.status_code == 200:
                for m in re.findall(r'<loc>(.*?)</loc>', s.text):
                    discovered.add(m)
    except Exception:
        pass
    return discovered


def write_seed(discovered, output_base, source_label):
    ts = datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    outdir = Path(output_base) / ts
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for url in discovered:
        norm = normalize_url(url)
        if not norm:
            continue
        rows.append({'official_url': norm, 'discovered_from': source_label, 'status': 'pending', 'notes': ''})
    df = pd.DataFrame(rows)
    csv_path = outdir / 'discovered_sites.csv'
    xlsx_path = outdir / 'discovered_sites.xlsx'
    df.to_csv(csv_path, index=False)
    df.to_excel(xlsx_path, index=False)
    return csv_path, xlsx_path, outdir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input')
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--output', default='./output-run')
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()

    discovered = set()
    if args.test:
        # Seed from the provided test repo
        discovered |= discover_from_github('https://github.com/atakanaltok/awesome-useful-websites')
    elif args.input:
        if args.input.endswith('.csv') or '\n' in args.input:
            # treat as CSV or newline separated
            items = []
            if '\n' in args.input:
                items = args.input.splitlines()
            else:
                with open(args.input) as f:
                    items = [r.strip() for r in f.readlines()]
            for it in items:
                discovered.add(it)
        elif 'github.com' in args.input:
            discovered |= discover_from_github(args.input)
        else:
            discovered |= discover_from_website(args.input)
    else:
        print('No input - try --test or --input')
        return

    csv_path, xlsx_path, outdir = write_seed(discovered, args.output, args.input or 'test')
    print('Wrote seed to', csv_path, xlsx_path)

if __name__ == '__main__':
    main()
