from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from playwright.async_api import Browser, Page, async_playwright

from .config import settings

COOKIE_TEXTS = [
    "Accept",
    "Agree",
    "I agree",
    "Continue",
    "OK",
    "Got it",
    "Allow all",
    "接受",
    "同意",
    "确认",
    "我知道了",
]


DOM_COLLECTOR = """
() => {
  const isVisible = (el, rect, style) => {
    if (!rect || rect.width < 40 || rect.height < 30) return false;
    if (style.display === 'none' || style.visibility === 'hidden') return false;
    if (Number(style.opacity || 1) < 0.05) return false;
    if (rect.bottom < 0 || rect.right < 0) return false;
    if (rect.top > window.scrollY + window.innerHeight * 4) return false;
    return true;
  };
  const selectorFor = (el) => {
    const tag = el.tagName.toLowerCase();
    if (el.id) return `${tag}#${CSS.escape(el.id)}`;
    const cls = [...el.classList].slice(0, 3).map(c => `.${CSS.escape(c)}`).join('');
    return cls ? `${tag}${cls}` : tag;
  };
  const candidates = [];
  const nodes = document.querySelectorAll('header, nav, main, section, article, aside, footer, [role], div, ul, ol');
  for (const el of nodes) {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    const text = (el.innerText || '').replace(/\\s+/g, ' ').trim();
    const linkCount = el.querySelectorAll('a[href]').length;
    if (!isVisible(el, rect, style)) continue;
    if (!text && !linkCount) continue;
    const absolute = {
      x: Math.max(0, rect.x + window.scrollX),
      y: Math.max(0, rect.y + window.scrollY),
      width: rect.width,
      height: rect.height
    };
    candidates.push({
      tag: el.tagName.toLowerCase(),
      id: el.id || null,
      className: el.className ? String(el.className) : '',
      role: el.getAttribute('role'),
      selector: selectorFor(el),
      text: text.slice(0, 500),
      textLength: text.length,
      linkCount,
      childCount: el.children.length,
      bbox: absolute
    });
  }
  return {
    title: document.title,
    url: location.href,
    viewport: { width: window.innerWidth, height: window.innerHeight },
    document: { width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight },
    elements: candidates
  };
}
"""


EXTRACTOR = """
({ selectors }) => {
  const normalize = (text) => (text || '').replace(/\\s+/g, ' ').trim();
  const badHref = (href) => !href || href === '#' || href.startsWith('javascript:');
  const result = [];
  const seen = new Set();
  selectors.forEach((selector) => {
    let root = null;
    try { root = document.querySelector(selector); } catch (e) { root = null; }
    if (!root) return;
    const anchors = [...root.querySelectorAll('a[href]')];
    anchors.forEach((a) => {
      const title = normalize(a.innerText || a.getAttribute('title') || a.getAttribute('aria-label'));
      const href = a.href;
      if (!title || title.length < 3 || badHref(href)) return;
      const rect = a.getBoundingClientRect();
      const key = `${title}|${href}`;
      if (seen.has(key)) return;
      seen.add(key);
      result.push({
        title,
        url: href,
        raw_text: normalize(a.closest('li, article, div, p')?.innerText || title).slice(0, 1200),
        x: rect.x + window.scrollX,
        y: rect.y + window.scrollY
      });
    });
    if (!anchors.length) {
      const text = normalize(root.innerText).slice(0, 1200);
      if (text.length >= 8) {
        const rect = root.getBoundingClientRect();
        result.push({ title: text, url: null, raw_text: text, x: rect.x + window.scrollX, y: rect.y + window.scrollY });
      }
    }
  });
  result.sort((a, b) => (a.y - b.y) || (a.x - b.x));
  return result;
}
"""


class BrowserService:
    async def capture(self, url: str, screenshot_path: Path, html_path: Path) -> dict[str, Any]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                context = await browser.new_context(
                    ignore_https_errors=True,
                    viewport={"width": settings.viewport_width, "height": settings.viewport_height},
                    user_agent=(
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36"
                    ),
                )
                page = await context.new_page()
                await self._goto(page, url)
                await self._dismiss_cookies(page)
                await page.screenshot(path=str(screenshot_path), full_page=True)
                html_path.write_text(await page.content(), encoding="utf-8")
                dom = await page.evaluate(DOM_COLLECTOR)
                return dom
            finally:
                await browser.close()

    async def extract_items(self, url: str, selectors: list[str], screenshot_path: Path, html_path: Path) -> list[dict[str, Any]]:
        async with async_playwright() as p:
            browser: Browser = await p.chromium.launch(headless=True)
            try:
                context = await browser.new_context(
                    ignore_https_errors=True,
                    viewport={"width": settings.viewport_width, "height": settings.viewport_height},
                )
                page = await context.new_page()
                await self._goto(page, url)
                await self._dismiss_cookies(page)
                await page.screenshot(path=str(screenshot_path), full_page=True)
                html_path.write_text(await page.content(), encoding="utf-8")
                return await page.evaluate(EXTRACTOR, {"selectors": selectors})
            finally:
                await browser.close()

    async def _goto(self, page: Page, url: str) -> None:
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=settings.browser_timeout_ms)
        except Exception:
            if url.startswith("https://"):
                await page.goto("http://" + url.removeprefix("https://"), wait_until="domcontentloaded", timeout=settings.browser_timeout_ms)
            else:
                raise
        try:
            await page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        await page.wait_for_timeout(settings.browser_wait_ms)

    async def _dismiss_cookies(self, page: Page) -> None:
        for text in COOKIE_TEXTS:
            try:
                locator = page.get_by_text(text, exact=False).first
                if await locator.count():
                    await locator.click(timeout=800)
                    await page.wait_for_timeout(300)
            except Exception:
                continue


def capture_sync(url: str, screenshot_path: Path, html_path: Path) -> dict[str, Any]:
    return asyncio.run(BrowserService().capture(url, screenshot_path, html_path))


def extract_sync(url: str, selectors: list[str], screenshot_path: Path, html_path: Path) -> list[dict[str, Any]]:
    return asyncio.run(BrowserService().extract_items(url, selectors, screenshot_path, html_path))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
