#!/usr/bin/env python3
"""Fetch a web page and extract design cues as JSON.

Uses only the Python standard library. A local Chrome/Edge (or Chromium) is
used *optionally* for JS rendering and screenshots; without one the script
falls back to static HTML.

Usage:
    python fetch_page.py <url> [--out FILE] [--timeout SECONDS]
    python fetch_page.py <url> --render              # run JS in headless browser, then extract
    python fetch_page.py <url> --screenshots DIR     # also save desktop + mobile PNGs (implies --render)
    python fetch_page.py <url> --browser PATH        # explicit Chrome/Edge/Chromium binary
    python fetch_page.py <url> --allow-private       # local testing only: allow loopback/private targets

Safety guards (SSRF / resource limits, on by default):
  - only http/https URLs, no credentials in the URL;
  - every host name is resolved and ALL addresses must be public: loopback,
    RFC1918 / ULA private, link-local, cloud metadata, multicast, reserved and
    non-global ranges are refused;
  - every redirect target and every stylesheet URL is re-checked the same way;
  - HTML is capped at 5 MB, each CSS file at 1.5 MB, total CSS at 4 MB and at
    most 12 stylesheets per page; responses are read in chunks and aborted as
    soon as a limit is crossed;
  - one wall-clock budget (60 s) covers the HTML fetch, CSS fetches and browser
    rendering; error messages never include local paths or environment values.

Output (stdout or --out file) includes:
{
  "url": "...", "final_url": "...", "status": 200,
  "title": "...", "meta_description": "...", "lang": "en", "theme_color": "#...",
  "headings": [{"level": 1, "text": "..."}, ...],
  "cta_texts": ["Start free trial", ...],
  "structure": {"header": 1, "nav": 1, "main": 1, "section": 6, ...},
  "css_variables": {"--color-primary": "#...", ...},
  "fonts": ["Inter", ...],
  "font_stacks": [{"raw": "var(--font-sans)", "resolved": "Inter, system-ui, sans-serif", "families": ["Inter", "system-ui", "sans-serif"], "count": 12}],
  "font_variables": {"--font-sans": "Inter, system-ui, sans-serif"},
  "font_faces": [{"family": "Inter", "weight": "400", "style": "normal", "display": "swap", "formats": ["woff2"]}],
  "font_sizes": [{"value": "16px", "count": 12}, ...],
  "colors": [{"value": "#...", "count": 12, "context": "..."}, ...],
  "radii": [{"value": "8px", "count": 5}, ...],
  "breakpoints": [{"value": "(max-width: 768px)", "count": 4}, ...],
  "motion": {"transition_declarations": 12, "animation_declarations": 3,
             "keyframes": ["fadeIn"], "durations": [...], "easings": [...], "samples": [...]},
  "reduced_motion_aware": true,
  "render": {"used": true, "browser": "chrome.exe", "html_bytes": 90210, "warnings": []},
  "screenshots": [{"kind": "desktop", "viewport": "1440x2400", "path": "..."}, ...],
  "warnings": [...]
}

The goal is precise values (colors, fonts, type scale, radii, breakpoints,
motion) that page-text extraction usually drops. Screenshots are viewport
sized (desktop 1440x2400, mobile 390x1600): they cover the first two screens
well, not a stitched full-page capture.
"""

import argparse
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

VIEWPORTS = {"desktop": (1440, 2400), "mobile": (390, 1600)}

# ---- safety guards (SSRF + resource limits) ----
MAX_HTML_BYTES = 5 * 1024 * 1024          # 5 MB per HTML response
MAX_CSS_BYTES = 1_500_000                 # 1.5 MB per stylesheet
MAX_CSS_TOTAL_BYTES = 4 * 1024 * 1024     # 4 MB of CSS per page
MAX_CSS_FILES = 12
MAX_TOTAL_SECONDS = 60.0                  # wall-clock budget for one page
BLOCKED_HOSTS = {
    "metadata.google.internal",
    "metadata",
    "instance-data",
}


class FetchError(Exception):
    """Raised when a URL, host or response is rejected by the safety guards."""


def _ip_is_blocked(ip):
    """True for any address that is not a normal public unicast target."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or not ip.is_global
    )


def check_url(url, allow_private=False):
    """Validate scheme, host and every resolved IP before any request is made."""
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    except ValueError:
        raise FetchError("URL 格式不合法")
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise FetchError("仅允许 http / https URL（收到：{}）".format(scheme or "空"))
    host = (parsed.hostname or "").strip("[]")
    if not host:
        raise FetchError("URL 缺少主机名")
    if parsed.username or parsed.password:
        raise FetchError("URL 不应包含用户名或密码")
    if allow_private:
        return url
    if host.lower().rstrip(".") in BLOCKED_HOSTS:
        raise FetchError("拒绝访问内部主机名：{}".format(host))
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise FetchError("无法解析主机名：{}".format(host))
    if not infos:
        raise FetchError("无法解析主机名：{}".format(host))
    for info in infos:
        address = str(info[4][0]).split("%")[0]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            raise FetchError("主机解析到无法识别的地址：{}".format(host))
        if _ip_is_blocked(ip):
            raise FetchError("拒绝访问受限地址（内网 / 回环 / 保留 / 元数据）：{}".format(host))
    return url


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-run the URL + IP checks on every redirect target."""

    def __init__(self, allow_private=False):
        super().__init__()
        self.allow_private = allow_private

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        check_url(target, self.allow_private)
        return super().redirect_request(req, fp, code, msg, headers, target)


class FetchBudget:
    """Wall-clock deadline + safety settings shared by HTML and CSS requests."""

    def __init__(self, timeout, allow_private=False, total_seconds=MAX_TOTAL_SECONDS):
        self.timeout = timeout
        self.allow_private = allow_private
        self.deadline = time.monotonic() + total_seconds

    def remaining(self):
        return self.deadline - time.monotonic()

    def request_timeout(self, fallback):
        left = self.remaining()
        if left <= 0:
            raise FetchError("采集总时长超过上限（{} 秒）".format(int(MAX_TOTAL_SECONDS)))
        return max(1.0, min(fallback, left))

    def opener(self):
        return urllib.request.build_opener(_SafeRedirectHandler(self.allow_private))


def _read_limited(resp, limit, label):
    """Stream a response and abort as soon as it exceeds `limit` bytes."""
    chunks = []
    total = 0
    while True:
        chunk = resp.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise FetchError("{}响应超过大小上限（{} 字节），已中止".format(label, limit))
        chunks.append(chunk)
    return b"".join(chunks)


def _decode(raw, headers):
    charset = None
    ctype = headers.get("Content-Type", "")
    match = re.search(r"charset=([\w-]+)", ctype, re.I)
    if match:
        charset = match.group(1)
    if not charset:
        head = raw[:4096].decode("ascii", errors="ignore")
        match = re.search(r'charset=["\']?([\w-]+)', head, re.I)
        if match:
            charset = match.group(1)
    for enc in (charset, "utf-8", "gbk", "latin-1"):
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def fetch(url, timeout, budget=None):
    budget = budget or FetchBudget(timeout)
    check_url(url, budget.allow_private)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,zh;q=0.9"})
    with budget.opener().open(req, timeout=budget.request_timeout(timeout)) as resp:
        raw = _read_limited(resp, MAX_HTML_BYTES, "HTML ")
        return _decode(raw, resp.headers), resp.geturl(), resp.status


def strip_tags(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<[^>]+>", " ", html)
    html = html.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", html).strip()


def extract_headings(html):
    out = []
    for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1>", html, re.I | re.S):
        text = strip_tags(m.group(2))
        if text:
            out.append({"level": int(m.group(1)), "text": text[:200]})
    return out


def extract_meta(html):
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    if m:
        title = strip_tags(m.group(1))

    def meta_content(attr, key):
        patterns = (
            r'<meta[^>]+{attr}=["\']{key}["\'][^>]+content=["\'](.*?)["\']',
            r'<meta[^>]+content=["\'](.*?)["\'][^>]+{attr}=["\']{key}["\']',
        )
        for pattern in patterns:
            found = re.search(pattern.format(attr=attr, key=re.escape(key)), html, re.I | re.S)
            if found:
                return strip_tags(found.group(1))
        return ""

    desc = (
        meta_content("name", "description")
        or meta_content("property", "og:description")
    )
    return title, desc


def extract_page_meta(html):
    lang_match = re.search(r'<html[^>]*\blang=["\']([^"\']+)["\']', html, re.I)
    theme_match = re.search(
        r'<meta[^>]+name=["\']theme-color["\'][^>]+content=["\']([^"\']+)["\']', html, re.I
    ) or re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']theme-color["\']', html, re.I
    )
    return {
        "lang": lang_match.group(1).strip() if lang_match else "",
        "theme_color": theme_match.group(1).strip() if theme_match else "",
    }


CTA_HINT_RE = re.compile(r"(btn|button|cta|primary|call-to-action|get-started|sign-?up|try-?free|subscribe)", re.I)


def extract_cta_texts(html):
    """Button / link texts that look like calls to action (class or role hints)."""
    texts = []
    for match in re.finditer(r"<(a|button)\b([^>]*)>(.*?)</\1>", html, re.I | re.S):
        attrs, inner = match.group(2), match.group(3)
        text = strip_tags(inner)
        if not 2 <= len(text) <= 40:
            continue
        hinted = (
            CTA_HINT_RE.search(attrs)
            or re.search(r'type=["\']submit["\']', attrs, re.I)
            or re.search(r'role=["\']button["\']', attrs, re.I)
        )
        if hinted and text not in texts:
            texts.append(text)
        if len(texts) >= 12:
            break
    return texts


def extract_structure(html):
    return {
        tag: len(re.findall(r"<{0}\b".format(tag), html, re.I))
        for tag in ("header", "nav", "main", "section", "article", "aside", "footer", "form")
    }


def extract_css(html, base_url="", budget=None):
    """Inline <style> blocks plus external stylesheets (best effort, guarded)."""
    budget = budget or FetchBudget(8.0)
    chunks = []
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", html, re.I | re.S):
        chunks.append(m.group(1))

    links = re.findall(r'<link[^>]+rel=["\'][^"\']*stylesheet[^"\']*["\'][^>]*>', html, re.I)
    warnings = []
    total_css = 0
    for tag in links[:MAX_CSS_FILES]:
        href = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
        if not href:
            continue
        css_url = urllib.parse.urljoin(base_url, href.group(1))
        try:
            check_url(css_url, budget.allow_private)
            remaining_total = MAX_CSS_TOTAL_BYTES - total_css
            if remaining_total <= 0:
                warnings.append("css skipped (total CSS budget reached): {}".format(css_url))
                break
            req = urllib.request.Request(css_url, headers={"User-Agent": UA})
            with budget.opener().open(req, timeout=budget.request_timeout(8.0)) as resp:
                body = _read_limited(resp, min(MAX_CSS_BYTES, remaining_total), "CSS ")
            total_css += len(body)
            chunks.append(_decode(body, resp.headers))
        except FetchError as exc:
            warnings.append("css skipped: {} ({})".format(css_url, exc))
        except Exception as exc:  # noqa: BLE001 - best effort, report in warnings
            warnings.append("css fetch failed: {} ({})".format(css_url, type(exc).__name__))
    if len(links) > MAX_CSS_FILES:
        warnings.append("css files truncated: {} stylesheets found, only first {} requested".format(
            len(links), MAX_CSS_FILES))
    return "\n".join(chunks), warnings


def extract_css_variables(css):
    out = {}
    for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;{}]+)", css):
        key, value = m.group(1), m.group(2).strip()
        if len(value) > 120:
            continue
        out.setdefault(key, value)
    return out


def extract_fonts(css):
    fonts = []
    for m in re.finditer(r"font-family\s*:\s*([^;{}]+)", css, re.I):
        for family in m.group(1).split(","):
            name = family.strip().strip("\"'")
            name = re.sub(r"\s+", " ", name)
            if name and len(name) < 60 and name.lower() not in ("inherit", "unset"):
                if name not in fonts:
                    fonts.append(name)
    return fonts[:40]


VAR_REF_RE = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)")


def collect_css_vars_full(css):
    """First definition of every custom property, long values included (for var() resolution)."""
    variables = {}
    for match in re.finditer(r"(--[\w-]+)\s*:\s*([^;{}]+)", css):
        name = match.group(1)
        value = re.sub(r"\s+", " ", match.group(2).strip())
        if 0 < len(value) <= 300:
            variables.setdefault(name, value)
    return variables


def resolve_css_value(value, variables, depth=5):
    """Expand var(--x) references (including nested / fallback form) up to `depth` passes."""
    resolved = value
    for _ in range(depth):
        def replace(match):
            name, fallback = match.group(1), match.group(2)
            if name in variables:
                return variables[name]
            return fallback.strip() if fallback is not None else match.group(0)
        updated = VAR_REF_RE.sub(replace, resolved)
        if updated == resolved:
            break
        resolved = updated
    return re.sub(r"\s+", " ", resolved).strip()


def split_families(value):
    families = []
    for chunk in value.split(","):
        name = chunk.strip().strip("\"'").strip()
        if not name or name.lower().startswith("var("):
            continue
        # Weights (600) and sizes (14px) are not font stacks.
        if re.fullmatch(r"-?\d*\.?\d+\s*[a-z%]*", name, re.I):
            continue
        if not re.search(r"[a-zA-Z\u4e00-\u9fff]", name):
            continue
        if len(name) < 60 and name.lower() not in ("inherit", "initial", "unset", "revert"):
            families.append(name)
    return families


def extract_font_stacks(css):
    """Resolve var(--font-*) chains so `font-family: var(--font-sans)` yields real families."""
    variables = collect_css_vars_full(css)
    counter = Counter()
    for match in re.finditer(r"font-family\s*:\s*([^;{}!]+)", css, re.I):
        raw = re.sub(r"\s+", " ", match.group(1).strip())
        if 2 <= len(raw) <= 200 and raw.lower() not in ("inherit", "unset", "initial"):
            counter[raw] += 1

    stacks = []
    families_ordered = []
    seen = set()
    for raw, count in counter.most_common(15):
        resolved = resolve_css_value(raw, variables)
        families = split_families(resolved)
        for family in families:
            if family not in seen:
                seen.add(family)
                families_ordered.append(family)
        stacks.append({"raw": raw, "resolved": resolved, "families": families, "count": count})

    font_variables = {}
    for name, value in variables.items():
        if "font" not in name.lower():
            continue
        resolved = resolve_css_value(value, variables)
        families = split_families(resolved)
        if not families:
            continue  # weights / sizes like --font-weight-bold: 600 are not stacks
        font_variables[name] = resolved
        for family in families:
            if family not in seen:
                seen.add(family)
                families_ordered.append(family)

    return stacks, families_ordered[:40], font_variables


def extract_colors(css):
    pattern = re.compile(
        r"#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b|"
        r"rgba?\([^)]*\)|hsla?\([^)]*\)",
        re.I,
    )
    counter = Counter()
    first_seen = {}
    for m in pattern.finditer(css):
        value = m.group(0)
        counter[value] += 1
        first_seen.setdefault(value, css[max(0, m.start() - 60) : m.end() + 20].strip())
    return [
        {"value": value, "count": count, "context": first_seen[value]}
        for value, count in counter.most_common(40)
    ]


DURATION_RE = re.compile(r"\b\d*\.?\d+(?:ms|s)\b")
EASING_RE = re.compile(
    r"cubic-bezier\([^)]*\)|steps\([^)]*\)|ease-in-out|ease-in|ease-out|ease|linear",
    re.I,
)
DECLARATION_RE = re.compile(
    r"(?:^|[;{\s])((?:-webkit-)?(?:transition|animation)(?:-[a-z-]+)?)\s*:\s*([^;{}]+)",
    re.I,
)


def counter_top(counter, limit=12):
    return [{"value": value, "count": count} for value, count in counter.most_common(limit)]


def extract_font_faces(css):
    faces = []
    for match in re.finditer(r"@font-face\s*\{([^}]*)\}", css, re.I | re.S):
        block = match.group(1)
        family = re.search(r"font-family\s*:\s*([^;]+)", block, re.I)
        weight = re.search(r"font-weight\s*:\s*([^;]+)", block, re.I)
        style = re.search(r"font-style\s*:\s*([^;]+)", block, re.I)
        display = re.search(r"font-display\s*:\s*([^;]+)", block, re.I)
        formats = re.findall(r"format\(([^)]+)\)", block, re.I)
        faces.append({
            "family": family.group(1).strip().strip("\"'") if family else "",
            "weight": weight.group(1).strip() if weight else "",
            "style": style.group(1).strip() if style else "",
            "display": display.group(1).strip() if display else "",
            "formats": [item.strip().strip("\"'") for item in formats][:4],
        })
    return faces[:30]


def extract_counter(css, declaration_re, limit=15, max_len=48):
    counter = Counter()
    for match in re.finditer(declaration_re, css, re.I):
        value = re.sub(r"\s+", " ", match.group(1).strip())
        if value and len(value) <= max_len:
            counter[value] += 1
    return counter_top(counter, limit)


def extract_motion(css):
    durations = Counter()
    easings = Counter()
    samples = Counter()
    keyframes = []
    transition_count = 0
    animation_count = 0
    for match in DECLARATION_RE.finditer(css):
        prop, value = match.group(1).lower(), match.group(2).strip()
        clean = re.sub(r"\s+", " ", value)
        is_shorthand = prop.endswith("transition") or prop.endswith("animation")
        if is_shorthand:
            if prop.endswith("transition"):
                transition_count += 1
            else:
                animation_count += 1
            if len(clean) <= 80:
                samples[clean] += 1
        if prop.endswith(("transition", "animation")) or prop.endswith(("-duration", "-delay")):
            for duration in DURATION_RE.findall(clean):
                durations[duration] += 1
        if prop.endswith("transition") or prop.endswith("animation") or prop.endswith("-timing-function"):
            for easing in EASING_RE.findall(clean):
                easings[easing.lower()] += 1
    for match in re.finditer(r"@(?:-webkit-)?keyframes\s+([\w-]+)", css, re.I):
        name = match.group(1)
        if name not in keyframes:
            keyframes.append(name)
    return {
        "transition_declarations": transition_count,
        "animation_declarations": animation_count,
        "keyframes": keyframes[:20],
        "durations": counter_top(durations, 10),
        "easings": counter_top(easings, 10),
        "samples": counter_top(samples, 8),
    }


# --------------------------------------------------------------------------
# Optional headless browser (Chrome / Edge / Chromium) for JS rendering and
# screenshots. Everything here degrades gracefully when no browser is found.
# --------------------------------------------------------------------------

BROWSER_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
BROWSER_NAMES = ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome")


def find_browser(explicit=None):
    """Return a path to a Chrome/Edge/Chromium binary, or '' if none found."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("WDL_BROWSER", "").strip()
    if env:
        candidates.append(env)
    candidates.extend(BROWSER_CANDIDATES)
    for name in BROWSER_NAMES:
        path = shutil.which(name)
        if path:
            candidates.append(path)
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        key = os.path.normcase(os.path.abspath(candidate))
        if key in seen:
            continue
        seen.add(key)
        if os.path.isfile(candidate):
            return candidate
    return ""


def _browser_cmd(browser, profile_dir):
    return [
        browser,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-networking",
        "--disable-sync",
        "--disable-component-update",
        "--no-pings",
        "--user-data-dir={}".format(profile_dir),
    ]


def dump_dom(url, browser, budget_ms, timeout):
    """Return (html, error). Runs the page's JS in headless browser and dumps the live DOM."""
    profile_dir = tempfile.mkdtemp(prefix="wdl-prof-")
    try:
        cmd = _browser_cmd(browser, profile_dir) + [
            "--virtual-time-budget={}".format(budget_ms),
            "--dump-dom",
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
        dom = proc.stdout.decode("utf-8", errors="replace")
        if proc.returncode != 0 and len(dom) < 200:
            err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
            return "", "exit {}: {}".format(proc.returncode, err[-1][:160] if err else "no stderr")
        return dom, ""
    except subprocess.TimeoutExpired:
        return "", "timeout after {}s".format(timeout)
    except Exception as exc:  # noqa: BLE001 - do not leak local paths in messages
        return "", type(exc).__name__
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def capture_screenshot(url, browser, out_path, width, height, budget_ms, timeout):
    """Write a PNG screenshot to out_path. Returns (ok, error)."""
    if os.path.exists(out_path):
        try:
            os.remove(out_path)
        except OSError:
            pass
    profile_dir = tempfile.mkdtemp(prefix="wdl-prof-")
    try:
        cmd = _browser_cmd(browser, profile_dir) + [
            "--window-size={},{}".format(width, height),
            "--virtual-time-budget={}".format(budget_ms),
            "--screenshot={}".format(out_path),
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
        if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
            return True, ""
        err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        return False, "exit {}: {}".format(proc.returncode, err[-1][:160] if err else "no file written")
    except subprocess.TimeoutExpired:
        return False, "timeout after {}s".format(timeout)
    except Exception as exc:  # noqa: BLE001 - do not leak local paths in messages
        return False, type(exc).__name__
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def page_slug(url):
    parsed = urllib.parse.urlparse(url)
    raw = (parsed.netloc + parsed.path).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return slug[:48] or "page"


def extract_page_cues(html, css):
    title, desc = extract_meta(html)
    page_meta = extract_page_meta(html)
    font_stacks, resolved_fonts, font_variables = extract_font_stacks(css)
    return {
        "title": title,
        "meta_description": desc,
        "lang": page_meta["lang"],
        "theme_color": page_meta["theme_color"],
        "headings": extract_headings(html),
        "cta_texts": extract_cta_texts(html),
        "structure": extract_structure(html),
        "css_variables": extract_css_variables(css),
        "fonts": resolved_fonts or extract_fonts(css),
        "font_stacks": font_stacks,
        "font_variables": font_variables,
        "colors": extract_colors(css),
        "font_faces": extract_font_faces(css),
        "font_sizes": extract_counter(css, r"font-size\s*:\s*([^;{}]+)", limit=15),
        "radii": extract_counter(css, r"border(?:-[a-z]+)?-radius\s*:\s*([^;{}]+)", limit=10),
        "breakpoints": extract_counter(css, r"@media([^{]+)\{", limit=10, max_len=80),
        "motion": extract_motion(css),
        "reduced_motion_aware": "prefers-reduced-motion" in css,
    }


def build_report(url, timeout, render=False, screenshots_dir=None, browser_path=None, budget_ms=5000,
                 allow_private=False):
    budget = FetchBudget(timeout, allow_private=allow_private)
    check_url(url, allow_private)
    html, final_url, status = fetch(url, timeout, budget)
    warnings = []
    render_info = {"used": False, "browser": "", "html_bytes": len(html), "warnings": []}
    screenshots = []

    browser = ""
    if render or screenshots_dir:
        browser = find_browser(browser_path)
        if not browser:
            message = "no headless browser found (set WDL_BROWSER or install Chrome/Edge); falling back to static HTML"
            warnings.append(message)
            render_info["warnings"].append(message)
        elif budget.remaining() <= 2:
            message = "total time budget exhausted; skipped browser rendering and screenshots"
            warnings.append(message)
            render_info["warnings"].append(message)
        else:
            render_info["browser"] = os.path.basename(browser)
            render_timeout = max(5.0, min(max(timeout, 25.0), budget.remaining()))
            dom, error = dump_dom(url, browser, budget_ms, render_timeout)
            if dom and len(dom) > 200:
                html = dom
                render_info["used"] = True
                render_info["html_bytes"] = len(dom)
            else:
                message = "render failed, extracted from static HTML" + (" ({})".format(error) if error else "")
                warnings.append(message)
                render_info["warnings"].append(message)

    css, css_warnings = extract_css(html, base_url=final_url, budget=budget)
    warnings.extend(css_warnings)
    cues = extract_page_cues(html, css)

    if screenshots_dir and browser:
        out_dir = Path(screenshots_dir)
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            slug = page_slug(url)
            for kind, (width, height) in VIEWPORTS.items():
                if budget.remaining() <= 2:
                    warnings.append("screenshot skipped: {} (total time budget exhausted)".format(kind))
                    continue
                out_path = str((out_dir / "{}-{}.png".format(slug, kind)).resolve())
                shot_timeout = max(5.0, min(max(timeout, 30.0), budget.remaining()))
                ok, error = capture_screenshot(url, browser, out_path, width, height, budget_ms, shot_timeout)
                if ok:
                    screenshots.append({"kind": kind, "viewport": "{}x{}".format(width, height), "path": out_path})
                else:
                    warnings.append("screenshot failed: {} ({})".format(kind, error))
        except Exception as exc:  # noqa: BLE001
            warnings.append("screenshots failed: {}: {}".format(type(exc).__name__, exc))

    report = {
        "url": url,
        "final_url": final_url,
        "status": status,
    }
    report.update(cues)
    report["render"] = render_info
    report["screenshots"] = screenshots
    report["warnings"] = warnings
    return report


def main():
    parser = argparse.ArgumentParser(description="Fetch a page and extract design cues as JSON.")
    parser.add_argument("url", help="Page URL, including http:// or https://")
    parser.add_argument("--out", help="Write JSON to this file instead of stdout")
    parser.add_argument("--timeout", type=float, default=12.0, help="Request timeout in seconds")
    parser.add_argument("--render", action="store_true", help="Run JS in a headless browser (Chrome/Edge) before extracting")
    parser.add_argument("--screenshots", metavar="DIR", help="Save desktop + mobile PNG screenshots into DIR (implies --render)")
    parser.add_argument("--browser", help="Path to Chrome/Edge/Chromium binary (default: auto-detect, or env WDL_BROWSER)")
    parser.add_argument("--budget-ms", type=int, default=5000, help="Virtual time budget for JS to settle (default 5000)")
    parser.add_argument("--allow-private", action="store_true",
                        help="Local testing only: allow loopback/private targets (refused by default)")
    args = parser.parse_args()

    try:
        report = build_report(
            args.url, args.timeout,
            render=args.render, screenshots_dir=args.screenshots,
            browser_path=args.browser, budget_ms=args.budget_ms,
            allow_private=args.allow_private,
        )
    except FetchError as exc:
        report = {"url": args.url, "error": str(exc), "warnings": []}
    except urllib.error.HTTPError as exc:
        report = {"url": args.url, "error": "HTTP {}".format(exc.code), "warnings": []}
    except Exception as exc:  # noqa: BLE001 - keep local paths / env values out of the report
        report = {"url": args.url, "error": "{}（未预期错误）".format(type(exc).__name__), "warnings": []}

    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("saved to {}".format(args.out), file=sys.stderr)
    else:
        # Avoid Windows console encoding errors when printing non-ASCII.
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
