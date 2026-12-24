"""SSRF-safe URL and approved-domain validation utilities for the Web Agent."""

import ipaddress
import socket
from urllib.parse import urlparse


class UnsafeURLError(ValueError):
    """Raised when an outbound URL fails safety or allowlist validation."""


def is_private_or_local_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_outbound_url(
    url: str,
    *,
    allowed_domains: set[str] | None = None,
    require_https: bool = True,
    resolve_dns: bool = False,
) -> str:
    """Validate an outbound URL strictly against scheme, credentials, host, and SSRF rules."""
    if not url or not isinstance(url, str):
        raise UnsafeURLError("URL must be a non-empty string.")
    cleaned = url.strip()
    parsed = urlparse(cleaned)

    allowed_schemes = {"https"} if require_https else {"http", "https"}
    if parsed.scheme.lower() not in allowed_schemes:
        raise UnsafeURLError(f"Blocked URL scheme '{parsed.scheme}'.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with embedded credentials are not allowed.")

    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeURLError("URL must include a hostname.")
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
        raise UnsafeURLError("Local or loopback URLs are blocked.")

    # Block raw IP literals targeting private/local ranges
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and is_private_or_local_ip(host):
        raise UnsafeURLError("Private or reserved IP destinations are blocked.")

    if allowed_domains is not None:
        normalized_allow = {d.lower().lstrip(".").rstrip(".") for d in allowed_domains if d}
        if not any(host == d or host.endswith(f".{d}") for d in normalized_allow):
            raise UnsafeURLError(f"Host '{host}' is not in approved company domains.")

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror as exc:
            raise UnsafeURLError(f"Could not resolve hostname '{host}'.") from exc
        for info in infos:
            addr = info[4][0]
            if is_private_or_local_ip(addr):
                raise UnsafeURLError("Hostname resolves to a blocked private/local address.")

    return cleaned


def extract_domain(url: str | None) -> str | None:
    if not url:
        return None
    try:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
        return host[4:] if host.startswith("www.") else (host or None)
    except Exception:
        return None
