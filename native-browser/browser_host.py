#!/usr/bin/env python3
"""Seren7 NB-CP008: local native Chromium worker. Private stdio, not a network service.
Requires Playwright and installed Chromium. The approved UI is not modified by this candidate.
"""
import argparse
import asyncio
import ipaddress
import json
import sys
import time
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

MAX_URL = 2048
MAX_TEXT = 100_000
MAX_TABS = 12
MAX_LINE = 16384


def address(raw):
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_URL:
        raise ValueError('invalid_address')
    raw = raw.strip()
    if any(c.isspace() or ord(c) < 32 for c in raw) or '\\' in raw:
        raise ValueError('invalid_address')
    u = urlsplit(raw)
    if u.scheme != 'https' or not u.hostname or u.username is not None or u.password is not None:
        raise ValueError('https_address_required')
    host = u.hostname.rstrip('.').lower()
    if host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')) or '.' not in host:
        raise ValueError('public_hostname_required')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None and not ip.is_global:
        raise ValueError('public_address_required')
    try:
        if u.port not in (None, 443):
            raise ValueError('https_default_port_required')
    except ValueError:
        raise ValueError('invalid_port') from None
    return raw


async def read_dom(page):
    # Fixed read-only expression; no caller-supplied JavaScript is accepted.
    text = await page.locator('body').inner_text(timeout=5000)
    return {'title': (await page.title())[:500], 'url': page.url,
            'text': text[:MAX_TEXT], 'truncated': len(text) > MAX_TEXT,
            'scope': 'rendered DOM text; not independently verified'}


class BrowserHost:
    def __init__(self, context):
        self.context = context
        self.tabs = {}
        self.seq = 0
        self.jobs = {}
        self.epoch = {}
        self.receipts = {}
        self.tab_lock = asyncio.Lock()
        self.closing = set()

    def page(self, tab):
        if not isinstance(tab, str) or tab not in self.tabs or tab in self.closing:
            raise ValueError('unknown_tab')
        return self.tabs[tab]

    async def new_tab(self):
        async with self.tab_lock:
            if len(self.tabs) >= MAX_TABS:
                raise ValueError('tab_limit')
            self.seq += 1
            tab = str(self.seq)
            page = await self.context.new_page()
            self.tabs[tab] = page
            self.epoch[tab] = 0
            return {'tab': tab, 'url': page.url}

    async def _invalidate(self, tab, page):
        self.epoch[tab] += 1
        self.receipts.pop(tab, None)
        job = self.jobs.get(tab)
        if job and not job.done():
            job.cancel()
            await asyncio.gather(job, return_exceptions=True)
        # Stop loading through the existing engine; never publish stale evidence.
        try:
            await page.evaluate('window.stop()')
        except Exception:
            pass

    async def stop(self, tab):
        page = self.page(tab)
        self.closing.add(tab)  # reject overlapping navigation until stop completes
        try:
            await self._invalidate(tab, page)
        finally:
            self.closing.discard(tab)
        return {'tab': tab, 'state': 'stopped'}

    async def close_tab(self, tab):
        page = self.page(tab)
        self.closing.add(tab)
        try:
            await self._invalidate(tab, page)
            await page.close()
        finally:
            self.tabs.pop(tab, None)
            self.epoch.pop(tab, None)
            self.receipts.pop(tab, None)
            self.closing.discard(tab)
        return {'tab': tab, 'state': 'closed'}

    async def _navigate(self, tab, operation, url=None):
        page = self.page(tab)
        if tab in self.jobs:
            raise ValueError('tab_busy')
        if operation == 'navigate':
            url = address(url)
        self.epoch[tab] += 1
        epoch = self.epoch[tab]
        self.receipts.pop(tab, None)
        started = time.monotonic()
        async def load():
            kwargs = {'wait_until': 'domcontentloaded', 'timeout': 15000}
            if operation == 'navigate':
                response = await page.goto(url, **kwargs)
            elif operation == 'back':
                response = await page.go_back(**kwargs)
            elif operation == 'forward':
                response = await page.go_forward(**kwargs)
            else:
                response = await page.reload(**kwargs)
            if response is None or not response.ok:
                raise RuntimeError('http_response_not_successful')
            address(page.url)
            result = await read_dom(page)
            if self.epoch.get(tab) != epoch or result['url'] != page.url:
                raise RuntimeError('stale_navigation')
            receipt = {'tab': tab, 'state': 'loaded', 'httpStatus': response.status,
                       'elapsedMs': round((time.monotonic()-started)*1000, 2), **result}
            self.receipts[tab] = (epoch, receipt)
            return receipt
        job = asyncio.create_task(load())
        self.jobs[tab] = job
        try:
            return await job
        except asyncio.CancelledError:
            return {'tab': tab, 'state': 'stopped'}
        except Exception as e:
            # Never convert browser error pages into retrieved evidence.
            self.receipts.pop(tab, None)
            return {'tab': tab, 'state': 'failed', 'error': str(e).splitlines()[0][:300],
                    'elapsedMs': round((time.monotonic()-started)*1000, 2)}
        finally:
            if self.jobs.get(tab) is job:
                self.jobs.pop(tab, None)

    async def execute(self, req):
        if not isinstance(req, dict):
            raise ValueError('object_required')
        op = req.get('op')
        if op == 'health':
            return {'state':'ready','renderer':'Chromium via Playwright','tabs':len(self.tabs),
                    'liveInternetVerified':False, 'interface':'private stdio'}
        if op == 'new_tab':
            return await self.new_tab()
        tab = req.get('tab')
        if op in ('navigate', 'back', 'forward', 'reload'):
            return await self._navigate(tab, op, req.get('url'))
        if op == 'stop':
            return await self.stop(tab)
        if op == 'close_tab':
            return await self.close_tab(tab)
        if op == 'snapshot':
            page = self.page(tab)
            saved = self.receipts.get(tab)
            if not saved or saved[0] != self.epoch[tab] or saved[1]['url'] != page.url or tab in self.jobs:
                raise ValueError('no_current_successful_navigation')
            return dict(saved[1])
        raise ValueError('unsupported_operation')


async def serve(args):
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=args.chromium, headless=not args.visible)
        # Ephemeral cookie jar; no page has access to stdio or a privileged JS bridge.
        context = await browser.new_context(accept_downloads=False, ignore_https_errors=False)
        host = BrowserHost(context)
        pending = set()
        active_ids = set()
        def send(obj):
            print(json.dumps(obj, ensure_ascii=True), flush=True)
        async def handle(req, rid):
            try:
                data = await host.execute(req)
                send({'id':rid,'ok': data.get('state') not in ('failed','stopped'), 'result':data})
            except Exception as e:
                send({'id':rid,'ok':False,'error':str(e).splitlines()[0][:300]})
            finally:
                active_ids.discard(rid)
        try:
            while True:
                line = await asyncio.to_thread(sys.stdin.buffer.readline, MAX_LINE+1)
                if not line:
                    break
                if len(line) > MAX_LINE or not line.endswith(b'\n'):
                    send({'id':None,'ok':False,'error':'line_limit'}); break
                try:
                    req = json.loads(line)
                    rid = req.get('id') if isinstance(req,dict) else None
                    if not isinstance(rid,str) or not rid or len(rid)>128 or rid in active_ids:
                        raise ValueError('unique_string_id_required')
                    if len(pending)>=24:
                        raise ValueError('request_limit')
                    active_ids.add(rid)
                    task = asyncio.create_task(handle(req,rid)); pending.add(task)
                    task.add_done_callback(pending.discard)
                except Exception as e:
                    send({'id':None,'ok':False,'error':str(e).splitlines()[0][:300]})
            # EOF means the controller disconnected; cancel and dispose all tabs.
        finally:
            for task in list(pending): task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            await context.close()
            await browser.close()


if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--chromium',default='/usr/bin/chromium')
    ap.add_argument('--visible',action='store_true')
    asyncio.run(serve(ap.parse_args()))
