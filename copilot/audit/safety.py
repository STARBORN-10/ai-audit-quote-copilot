"""Stops the audit from being used to reach private networks (SSRF)."""
from __future__ import annotations

import ipaddress
import socket
from functools import lru_cache
from urllib.parse import urlsplit


class UnsafeURL(ValueError):
    pass


def normalise(url: str) -> str:
    url = url.strip()
    if not url:
        raise UnsafeURL("Enter a website address.")
    if "://" not in url:
        url = "https://" + url
    return url


@lru_cache(maxsize=512)
def _host_is_public(host: str) -> bool:
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except (socket.gaierror, UnicodeError):
        raise UnsafeURL(f"Could not find {host}. Check the spelling.") from None
    return bool(addresses) and all(ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses)


def check(url: str) -> str:
    """Return the cleaned URL, or raise UnsafeURL with a message that can be shown to the user."""
    url = normalise(url)
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise UnsafeURL("That does not look like a website address.") from None
    if parts.scheme not in ("http", "https"):
        raise UnsafeURL("Only http and https addresses can be audited.")
    if not parts.hostname or parts.username or parts.password:
        raise UnsafeURL("That does not look like a website address.")
    if port not in (None, 80, 443):
        raise UnsafeURL("Only standard web ports can be audited.")
    if not _host_is_public(parts.hostname):
        raise UnsafeURL("That address is on a private network and cannot be audited.")
    return url
