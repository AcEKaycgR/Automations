# Web Extractor

An end-to-end scaffold for link discovery + site enrichment using Playwright + an abstracted LLM step. Includes:
- discover_links.py
- enrich_sites.py
- utils/
- config.yaml (template)
- Dockerfile + requirements

Test-mode uses: https://github.com/atakanaltok/awesome-useful-websites

Quickstart (local dev laptop):
1. python -m venv .venv && source .venv/bin/activate
2. pip install -r requirements.txt
3. playwright install
4. export OUTPUT_BASE=./output-run
5. python discover_links.py --input https://github.com/atakanaltok/awesome-useful-websites --config config.yaml --test
6. python enrich_sites.py --seed ./output-run/<timestamp>/discovered_sites.csv --config config.yaml --test
