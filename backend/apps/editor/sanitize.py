"""
Lightweight HTML sanitization for contentEditable-generated content.

Dependency-free filter: strips script/style/iframe tags, on* event handlers,
and javascript: URLs. NOT a general-purpose sanitizer — swap for bleach
if content is ever rendered in a stricter trust boundary.
"""

import re

_DANGEROUS_TAGS = re.compile(
    r"<\s*(script|style|iframe|object|embed|link|meta)\b[^>]*>.*?<\s*/\s*\1\s*>"
    r"|<\s*(script|style|iframe|object|embed|link|meta)\b[^>]*/?>",
    re.IGNORECASE | re.DOTALL,
    )
_EVENT_HANDLER_ATTR = re.compile(r'\s+on[a-z]+\s*=\s*(".*?"|\'.*?\'|[^\s>]+)', re.IGNORECASE)
_JS_URL = re.compile(r'(href|src)\s*=\s*(["\'])\s*javascript:.*?\2', re.IGNORECASE)


def sanitize_html(value: str) -> str:
    if not isinstance(value, str) or not value:
        return value
    cleaned = _DANGEROUS_TAGS.sub("", value)
    cleaned = _EVENT_HANDLER_ATTR.sub("", cleaned)
    cleaned = _JS_URL.sub(lambda m: f'{m.group(1)}="#"', cleaned)
    return cleaned
