"""Nobody sees a link that they are not allowed to open."""
import re
from html import unescape
from urllib.parse import urljoin, urlparse

import pytest

from tests.conftest import csrf


@pytest.mark.parametrize("who", ["district", "privacy", "admin", "it", "teacher", "coteacher", "observer", "parent"])
def test_links_open(app, who):
    c = app.test_client()
    r = c.post("/login", data={"_csrf": csrf(c), "email": f"{who}@demo.agrisensehub.com", "password": "agrisense-demo-2026"}, follow_redirects=True)
    todo, seen, bad = [r.request.path], {}, []
    while todo and len(seen) < 90:
        u = todo.pop(0)
        k = re.sub(r"[0-9a-f]{8,}|\d+", "N", u)
        if seen.setdefault(k, 0):
            continue
        seen[k] = 1
        r = c.get(u, follow_redirects=True)
        if r.status_code >= 400:
            bad.append((r.status_code, u))
        elif "html" in r.content_type:
            for a in re.findall(r'<a [^>]*href="([^"#][^"]*)"', r.get_data(as_text=True)):
                p = urlparse(urljoin("http://localhost" + u, unescape(a)))
                if p.netloc == "localhost" and p.scheme == "http":
                    todo.append(p.path + ("?" + p.query if p.query else ""))
    assert not bad
