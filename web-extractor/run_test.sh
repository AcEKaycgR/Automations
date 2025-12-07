#!/bin/bash
set -e
python discover_links.py --test --output ./output-run
# pick latest seed
seed=$(ls -td ./output-run/*/ | head -n1)/discovered_sites.csv
python enrich_sites.py --seed "$seed" --output ./output-run
