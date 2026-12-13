"""Exa Lite retrieval for Seren7. No retries, paid-mode upgrades or AI synthesis."""
import json
import re
import socket
import aiohttp
from public_document import public_url, resolve_public, PinnedResolver

HOST = 'api.exa.ai'
URL = 'https://' + HOST + '/search'
OBJECTIVE = ('Find relevant source documents for the query, prioritizing passages '
             'that can be checked against the original pages. Return supporting '
             'facts and omit unrelated material.')


def request_body(query):
    # Eight is the existing Seren7 result-panel limit; Lite is the approved
    # low-cost, low-latency choice. No domain filters or livecrawl options.
    return {'query': query, 'objective': OBJECTIVE, 'type': 'lite',
            'numResults': 8, 'contents': {'highlights': True}}


def normalize_exa(data):
    rows, seen = [], set()
    items = data.get('results') if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError('exa_format')
    for item in items[:32]:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) for k in ('title', 'url')):
            continue
        highlights = item.get('highlights')
        if not isinstance(highlights, list):
            continue
        try:
            url = public_url(item['url'])
        except (ValueError, TypeError):
            continue
        title = ' '.join(item['title'][:4000].split())[:180]
        excerpt = ' '.join(' '.join(h[:1100].split()) for h in highlights[:8] if isinstance(h, str))[:1100].strip()
        if title and excerpt and url not in seen:
            seen.add(url)
            rows.append({'title': title, 'url': url, 'excerpt': excerpt})
        if len(rows) >= 8:
            break
    return rows


async def request_json(body, key):
    ips = await resolve_public(HOST)
    connector = aiohttp.TCPConnector(resolver=PinnedResolver(HOST, ips), family=socket.AF_INET,
                                    use_dns_cache=False, force_close=True, limit=1)
    async with aiohttp.ClientSession(connector=connector, trust_env=False,
                                     cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False,
                                     timeout=aiohttp.ClientTimeout(total=8)) as session:
        async with session.post(URL, json=body, headers={'Accept': 'application/json',
                                'Accept-Encoding': 'identity', 'x-api-key': key},
                                allow_redirects=False) as response:
            if response.status != 200:
                raise ValueError('exa_http_' + str(response.status))
            if response.content_type != 'application/json' or response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
                raise ValueError('exa_format')
            data = bytearray()
            async for chunk in response.content.iter_chunked(32768):
                if len(data) + len(chunk) > 1_000_000:
                    raise ValueError('exa_size')
                data.extend(chunk)
            return json.loads(data)


async def exa_search(query, key, *, transport=request_json):
    return normalize_exa(await transport(request_body(query), key))
