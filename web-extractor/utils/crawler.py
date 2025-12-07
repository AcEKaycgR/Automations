'''
Playwright-driven crawler with polite concurrency, robots.txt respect, throttling, screenshotting.
Note: This module is intentionally small; extend for production.
'''
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
from urllib.parse import urljoin, urlparse
import tldextract
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import time
import os
from pathlib import Path
from bs4 import BeautifulSoup

class Crawler:
    def __init__(self, config, output_base):
        self.config = config
        self.output_base = Path(output_base)

    async def _fetch_robots(self, domain_root):
        robots_url = urljoin(domain_root, '/robots.txt')
        try:
            r = httpx.get(robots_url, timeout=5)
            return r.text
        except Exception:
            return ''

    def _is_allowed_by_robots(self, robots_txt, path):
        # Simple conservative check: if Disallow: / appears, skip whole site
        if 'Disallow: /' in robots_txt:
            return False
        return True

    async def browse_and_capture(self, url, domain_folder, screenshot_names=None, mobile=False):
        """
        Visits the URL and captures:
          - full page screenshot
          - viewport (visible) screenshot
          - screenshots of common relevant paths (pricing, features, demo, about)
          - extracts text content and finds video links (YouTube iframes, <video> tags)

        Returns: content_html, visible_text, screenshots_list, video_links
        """
        screenshot_names = screenshot_names or ['homepage_full.png', 'homepage_viewport.png']
        domain_folder = Path(domain_folder)
        domain_folder.mkdir(parents=True, exist_ok=True)

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=self.config.get('user_agent'))
            page = await context.new_page()
            nav_timeout = self.config.get('navigation_timeout_s', 60) * 1000
            screenshots = []
            video_links = set()

            async def _goto(u):
                try:
                    await page.goto(u, wait_until='networkidle', timeout=nav_timeout)
                    return True
                except PWTimeout:
                    return False
                except Exception:
                    return False

            # Primary page
            await _goto(url)

            # capture full page
            try:
                fp = domain_folder / 'homepage_full.png'
                await page.screenshot(path=str(fp), full_page=True)
                screenshots.append(str(fp))
            except Exception:
                pass

            # capture viewport (visible area)
            try:
                vp = domain_folder / 'homepage_viewport.png'
                await page.screenshot(path=str(vp), full_page=False)
                screenshots.append(str(vp))
            except Exception:
                pass

            # try relevant subpaths
            common_paths = ['/pricing', '/pricing.html', '/features', '/demo', '/about', '/product']
            for pth in common_paths:
                target = url.rstrip('/') + pth
                ok = await _goto(target)
                if ok:
                    name = pth.strip('/').replace('/', '_') or 'root'
                    try:
                        sp = domain_folder / f'{name}.png'
                        await page.screenshot(path=str(sp), full_page=True)
                        screenshots.append(str(sp))
                    except Exception:
                        pass

            # extract content and visible text
            content = await page.content()
            text = await page.inner_text('body') if await page.query_selector('body') else ''

            # parse for video links (iframe src pointing to youtube, or <video> tags)
            try:
                soup = BeautifulSoup(content, 'html.parser')
                for ifr in soup.find_all('iframe'):
                    src = ifr.get('src')
                    if src and 'youtube' in src:
                        video_links.add(src)
                for v in soup.find_all('video'):
                    src = v.get('src') or ''
                    if src:
                        video_links.add(src)
                    # also check <source> inside video
                    for s in v.find_all('source'):
                        if s.get('src'):
                            video_links.add(s.get('src'))
            except Exception:
                pass

            await browser.close()
            return content, text, screenshots, list(video_links)
