"""Bounded public-HTTPS retrieval. Chromium never makes upstream network requests."""
import asyncio
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit
import aiohttp
from aiohttp.abc import AbstractResolver

MAX_BODY = 2_000_000
MAX_REDIRECTS = 3
LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z')
DENIED = ('.localhost', '.local', '.internal', '.test', '.invalid', '.onion', '.home.arpa', '.lan', '.corp')


def public_url(raw):
    if not isinstance(raw, str) or not 1 <= len(raw) <= 2048:
        raise ValueError('invalid_address')
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in raw) or '\\' in raw:
        raise ValueError('invalid_address')
    u = urlsplit(raw)
    host = (u.hostname or '').lower()
    parts = host.split('.')
    if (u.scheme != 'https' or u.username is not None or u.password is not None
        or u.port not in (None, 443) or len(host) > 253 or len(parts) < 2
        or not all(LABEL.fullmatch(p) for p in parts) or not re.search('[a-z]', parts[-1])
        or host == 'localhost' or host.endswith(DENIED)):
        raise ValueError('public_https_hostname_required')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError('ip_literals_denied')
    return urlunsplit(('https', host, u.path or '/', u.query, ''))


def public_ipv4(value):
    ip = ipaddress.IPv4Address(value)
    if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local or ip.is_unspecified:
        raise ValueError('nonpublic_dns_answer')
    return str(ip)


async def resolve_public(host):
    answers = await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(host, 443, family=socket.AF_INET, type=socket.SOCK_STREAM), 4)
    ips = tuple(dict.fromkeys(public_ipv4(a[4][0]) for a in answers))
    if not ips or len(ips) > 32:
        raise ValueError('dns_answer_limit')
    return ips


class PinnedResolver(AbstractResolver):
    def __init__(self, host, ips):
        self.host = host
        self.ips = tuple(public_ipv4(ip) for ip in ips)
        if not self.ips:
            raise ValueError('empty_dns_answer')

    async def resolve(self, host, port=0, family=socket.AF_INET):
        if host != self.host or port != 443:
            raise OSError('unapproved_dns_request')
        return [{'hostname': host, 'host': ip, 'port': port, 'family': socket.AF_INET,
                 'proto': socket.IPPROTO_TCP, 'flags': socket.AI_NUMERICHOST} for ip in self.ips]

    async def close(self):
        pass


async def fetch_document(raw, resolve=resolve_public):
    url = public_url(raw)
    visited = set()
    for hop in range(MAX_REDIRECTS + 1):
        if url in visited:
            raise ValueError('redirect_loop')
        visited.add(url)
        host = urlsplit(url).hostname
        ips = await resolve(host)
        connector = aiohttp.TCPConnector(resolver=PinnedResolver(host, ips), family=socket.AF_INET,
            use_dns_cache=False, force_close=True, limit=1)
        async with aiohttp.ClientSession(connector=connector, trust_env=False, cookie_jar=aiohttp.DummyCookieJar(),
                timeout=aiohttp.ClientTimeout(total=10, connect=5, sock_read=5), auto_decompress=False) as session:
            async with session.get(url, allow_redirects=False, headers={'Accept':'text/html,application/xhtml+xml',
                    'Accept-Encoding':'identity', 'User-Agent':'Seren7-DocumentReader/1.0'}) as response:
                if response.status in (301,302,303,307,308):
                    if hop == MAX_REDIRECTS or not response.headers.get('Location'):
                        raise ValueError('redirect_limit')
                    url = public_url(urljoin(url, response.headers['Location']))
                    continue
                if response.status != 200:
                    raise ValueError('upstream_http_' + str(response.status))
                mime = response.headers.get('Content-Type', '')
                if response.content_type not in ('text/html', 'application/xhtml+xml'):
                    raise ValueError('html_document_required')
                if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
                    raise ValueError('unsupported_content_encoding')
                if response.content_length is not None and response.content_length > MAX_BODY:
                    raise ValueError('document_size_limit')
                body = bytearray()
                async for chunk in response.content.iter_chunked(65536):
                    if len(body) + len(chunk) > MAX_BODY:
                        raise ValueError('document_size_limit')
                    body.extend(chunk)
                return {'url':url, 'body':bytes(body), 'mime':mime, 'httpStatus':response.status}
    raise ValueError('redirect_limit')
