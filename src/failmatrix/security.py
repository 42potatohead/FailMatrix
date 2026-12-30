"""Safe presentation of untrusted CI evidence."""

import re
import unicodedata
from typing import Any
from urllib.parse import quote, unquote, urlsplit

REDACTED = "[redacted]"
_ESCAPE = re.compile(
    r"(?:\x1b\]|\x9d)[^\x07\x1b\x9c]*(?:\x07|\x1b\\|\x9c|$)"
    r"|(?:\x1b[P^_X]|\x90|\x98|\x9e|\x9f)[^\x1b\x9c]*(?:\x1b\\|\x9c|$)"
    r"|(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]"
    r"|\x1b[ -/]*[@-Z\\-_]"
)
_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?"
    r"(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|$)",
    re.DOTALL,
)
_KNOWN_TOKEN = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9_]{8,}|github_pat_[A-Za-z0-9_]{8,}"
    r"|xox[baprs]-[A-Za-z0-9-]{8,}|(?:AKIA|ASIA)[A-Z0-9]{16}"
    r"|sk_(?:live|test)_[A-Za-z0-9]{8,}|AIza[A-Za-z0-9_-]{35}"
    r"|npm_[A-Za-z0-9]{36}|hf_[A-Za-z0-9]{34}"
    r"|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b"
    # These can end in "-", so no \b follows. Every PyPI token starts with AgE.
    r"|\b(?:pypi-AgE[A-Za-z0-9_-]{16,}"
    r"|glpat-[A-Za-z0-9_-]{20,}(?:(?:\.[0-9a-z]{2})?\.[0-9a-z]{9})?)"
)
_AUTH = re.compile(r"(?i)\b(Bearer|Basic)[ \t]+[A-Za-z0-9._~+/=-]+")
_USERINFO = re.compile(r"(?i)(\b[a-z][a-z0-9+.-]*://)[^/\s?#]+@")
_URL = re.compile(r"https?://[^\s<>\"']+", re.I)
_SECRET_NAME = (
    r"(?:[A-Za-z0-9]+[-_])*"
    r"(?:password|passwd|token|secret|credential|credentials|api[-_]?key|private[-_]?key"
    r"|authorization|proxy[-_]?authorization|cookie|set[-_]?cookie|client[-_]?secret"
    r"|access[-_]?key(?:[-_]?id)?|connection[-_]?string)"
)
_LABEL = re.compile(
    rf"(?i)(?<![\w-])((?:[\"']?{_SECRET_NAME}[\"']?)\s*[:=][ \t]*)"
    r"[^\r\n]+"
)
_SECRET_BLOCK = re.compile(
    rf"(?im)^([ \t]*(?:{_SECRET_NAME})[ \t]*:[ \t]*)[|>][+-]?[^\n]*"
    r"(?:\n[ \t]+[^\n]*)+"
)
_HEADER = re.compile(
    r"(?im)^([ \t]*(?:authorization|proxy-authorization|cookie|set-cookie)"
    r"\s*:[ \t]*).*$"
)
_SECRET_KEY = re.compile(_SECRET_NAME, re.I)
_SIGNED = re.compile(
    r"(?i)(?:^|[&;])(?:sig|signature|key|code|se|sp|sv|x-amz-[^=]+|x-goog-[^=]+|"
    rf"awsaccesskeyid|googleaccessid|{_SECRET_NAME})="
)


def clean_text(value: str) -> str:
    """Remove terminal escape sequences, controls, and invisible formatting."""
    # Printable text has no escape initiators or control/format characters.
    # Keep the original string, especially for repeated report field names.
    if value.isprintable():
        return value
    value = _ESCAPE.sub("", value).replace("\r\n", "\n").replace("\r", "")
    return "".join(
        char
        for char in value
        if char in "\n\t" or unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
    )


def _signed_url(match: re.Match[str]) -> str:
    url = match[0]
    base, found, query = url.partition("?")
    if found and _SIGNED.search(unquote(query)):
        return base + "?" + REDACTED
    return url


class Redactor:
    """Remove known credentials and recognizable secret formats before use."""

    def __init__(self, token: str | None = None) -> None:
        variants = {token, quote(token, safe="")} if token else set()
        self._secrets = tuple(sorted(variants, key=lambda value: (-len(value), value)))

    def text(self, value: str) -> str:
        value = clean_text(value)
        for secret in self._secrets:
            value = value.replace(secret, REDACTED)
        value = _PRIVATE_KEY.sub(REDACTED, value)
        value = _URL.sub(_signed_url, value)
        value = _USERINFO.sub(r"\1" + REDACTED + "@", value)
        value = _HEADER.sub(r"\1" + REDACTED, value)
        value = _AUTH.sub(r"\1 " + REDACTED, value)
        value = _SECRET_BLOCK.sub(r"\1" + REDACTED, value)
        value = _LABEL.sub(r"\1" + REDACTED, value)
        return _KNOWN_TOKEN.sub(REDACTED, value)

    def data(self, value: Any, *, reuse_lists: bool = False) -> Any:
        """Sanitize a tree. Only reuse lists in a private copy of the input."""
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, dict):
            return {
                self.text(key): REDACTED
                if _SECRET_KEY.fullmatch(clean_text(key))
                else self.data(item, reuse_lists=reuse_lists)
                for key, item in value.items()
            }
        if reuse_lists and isinstance(value, list):
            for index, item in enumerate(value):
                value[index] = self.data(item, reuse_lists=True)
            return value
        if isinstance(value, (list, tuple)):
            return [self.data(item, reuse_lists=reuse_lists) for item in value]
        return value


def github_source_url(value: str) -> str | None:
    """Accept only HTTPS GitHub source links that are safe Markdown targets."""
    if not re.fullmatch(r"https://(?:api\.)?github\.com/[A-Za-z0-9_./-]+", value):
        return None
    return (
        value
        if not any(part in {".", ".."} for part in urlsplit(value).path.split("/"))
        else None
    )
