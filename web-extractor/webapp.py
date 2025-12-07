from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import Optional
import asyncio

from utils.crawler import Crawler
from utils.llm import AbstractLLM
from utils.validators import validate_listing

app = FastAPI(title="Web Extractor QA")


class QARequest(BaseModel):
    url: HttpUrl
    question: str


class QAResponse(BaseModel):
    url: HttpUrl
    answer: str
    metadata: Optional[dict] = None


def run_crawler_sync(cfg, url):
    crawler = Crawler(cfg, './tmp-webapp')

    async def _run():
        # use a temporary domain folder name
        domain = url.replace('://', '_').replace('/', '_')
        folder = './tmp-webapp/' + domain
        return await crawler.browse_and_capture(url, folder, ['homepage.png'])

    return asyncio.get_event_loop().run_until_complete(_run())


@app.post('/qa', response_model=QAResponse)
def qa_endpoint(req: QARequest):
    cfg = {}
    try:
        content, visible_text = run_crawler_sync(cfg, str(req.url))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'crawl error: {e}')

    # deterministic extraction (simple)
    from utils.enrich_sites import deterministic_extract
    det = deterministic_extract(content or '')

    llm = AbstractLLM(cfg)
    prompt = f"URL: {req.url}\nQUESTION: {req.question}\nDETERMINISTIC:{det}\nVISIBLE:\n{(visible_text or '')[:20000]}"
    model_result = llm.generate_json(prompt, {})

    # Basic attempt to create an answer field from model_result
    answer = None
    if isinstance(model_result, dict):
        # prefer snapshot.one_liner, then core_details.official_url, else fall back to a summary
        answer = model_result.get('snapshot', {}).get('one_liner')
    if not answer:
        # Fallback simple heuristic: return first 1000 chars of visible_text
        answer = (visible_text or '').strip()[:1000]

    return QAResponse(url=req.url, answer=answer, metadata={'deterministic': det})
