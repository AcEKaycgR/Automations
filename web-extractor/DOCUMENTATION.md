# Web Extractor Documentation

This document provides detailed instructions on how to set up and use the Web Extractor project.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Configuration](#configuration)
- [Usage](#usage)
  - [1. Discovering Links](#1-discovering-links)
  - [2. Enriching Sites](#2-enriching-sites)
- [Docker](#docker)
- [Testing](#testing)

## Prerequisites

Before you can run the Web Extractor, you need to have the following installed:

- **Python 3.11+**: You can download it from [python.org](https://www.python.org/downloads/).
- **Project Dependencies**: Install the required Python packages using pip:

  ```bash
  pip install -r requirements.txt
  ```

- **Playwright Browsers**: Install the necessary browsers for Playwright:

  ```bash
  playwright install
  ```

## Configuration

The project uses a `config.yaml` file for configuration. You can modify this file to change the behavior of the crawler and the enrichment process.

Here are the available configuration options:

| Parameter | Description | Default Value |
|---|---|---|
| `concurrency` | The number of concurrent workers to use for crawling. | `4` |
| `per_domain_concurrency` | The number of concurrent requests to the same domain. | `1` |
| `request_timeout_s` | The timeout for network requests in seconds. | `30` |
| `navigation_timeout_s` | The timeout for page navigation in seconds. | `60` |
| `retry_attempts` | The number of times to retry a failed request. | `3` |
| `backoff_base_s` | The base for the exponential backoff between retries. | `1.5` |
| `jitter` | Whether to add jitter to the backoff delay. | `true` |
| `user_agent` | The user agent to use for crawling. | `"Mozilla/5.0 (compatible; WebExtractor/1.0; +mailto:you@example.com)"` |
| `respect_robots` | Whether to respect the `robots.txt` file of the websites. | `true` |
| `min_results` | The minimum number of results to expect from the LLM. | `50` |
| `llm.provider` | The LLM provider to use. | `"abstract"` |
| `llm.model` | The LLM model to use. | `"<choose-later>"` |
| `llm.temperature` | The temperature for the LLM. | `0` |
| `llm.max_tokens` | The maximum number of tokens for the LLM. | `1500` |
| `persistence.engine` | The persistence engine to use. | `sqlite` |
| `persistence.path` | The path to the persistence database. | `"./state.db"` |
| `logging.level` | The logging level. | `INFO` |
| `output.base_path` | The base path for the output files. | `"./output-run"` |
| `output.screenshot_desktop` | The desktop screenshot resolution. | `[1280,800]` |
| `output.screenshot_mobile` | The mobile screenshot resolution. | `[375,812]` |

## Usage

The Web Extractor is a two-step process:

### 1. Discovering Links

The `discover_links.py` script is used to discover links from a given source. The source can be a GitHub repository, a website, a CSV file, or a text file with a list of URLs.

```bash
python discover_links.py --input <source> --output <output_directory>
```

- `--input`: The source to discover links from.
- `--output`: The directory to save the discovered links to. Defaults to `./output-run`.
- `--test`: Use the test repository to discover links.

The script will create a new directory in the output directory with a timestamp, and it will save the discovered links in a `discovered_sites.csv` and `discovered_sites.xlsx` file.

### 2. Enriching Sites

The `enrich_sites.py` script is used to enrich the discovered sites. It takes the `discovered_sites.csv` file as input and for each site, it:

- Takes screenshots of the homepage, pricing page, and features page.
- Extracts deterministic data from the site.
- Uses an LLM to fill in a JSON with more information about the site.
- Saves the enriched data in a `data.json` file for each site.
- Creates a final `enriched_listings.xlsx` and `enriched_listings.jsonl` file with all the enriched data.

```bash
python enrich_sites.py --seed <path_to_discovered_sites.csv> --output <output_directory>
```

- `--seed`: The path to the `discovered_sites.csv` file.
- `--output`: The directory to save the enriched data to. Defaults to `./output-run`.

## Docker

The project includes a `Dockerfile` to build a Docker container.

To build the container, run the following command:

```bash
docker build -t web-extractor .
```

To run the container, you can use the following command:

```bash
docker run -it -v $(pwd)/output-run:/output-run web-extractor
```

This will start a bash session inside the container. You can then run the `discover_links.py` and `enrich_sites.py` scripts as described in the [Usage](#usage) section.

## Testing

The project includes a `run_test.sh` script to run a test of the entire process. The script will:

1.  Run the `discover_links.py` script with the `--test` flag.
2.  Get the latest seed file from the output directory.
3.  Run the `enrich_sites.py` script with the seed file.

To run the test, execute the following command:

```bash
./run_test.sh
```
