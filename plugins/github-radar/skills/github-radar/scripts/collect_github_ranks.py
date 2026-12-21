#!/usr/bin/env python3
"""
GitHub Radar: Zero-dependency collector for interesting GitHub rankings.
Sources:
  1. trending     - GitHub Trending repositories (daily / weekly / monthly)
  2. developers   - GitHub Trending developers (daily / weekly / monthly)
  3. hellogithub  - HelloGitHub curated interesting open-source projects (Chinese)
  4. rising       - Newly created fast-rising GitHub repos (Search API)
  5. all          - Combined digest of trending + hellogithub + rising + developers
"""

import argparse
import datetime
import html as html_lib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def detect_proxy():
    for key in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    if sys.platform == "darwin":
        try:
            out = subprocess.check_output(["scutil", "--proxy"], text=True, timeout=3)
            https_on = re.search(r"HTTPSEnable\s*:\s*1", out)
            http_on = re.search(r"HTTPEnable\s*:\s*1", out)
            if https_on:
                host = re.search(r"HTTPSProxy\s*:\s*(\S+)", out)
                port = re.search(r"HTTPSPort\s*:\s*(\d+)", out)
                if host and port:
                    return f"http://{host.group(1)}:{port.group(1)}"
            if http_on:
                host = re.search(r"HTTPProxy\s*:\s*(\S+)", out)
                port = re.search(r"HTTPPort\s*:\s*(\d+)", out)
                if host and port:
                    return f"http://{host.group(1)}:{port.group(1)}"
        except Exception:
            pass
    return None


def detect_github_token():
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    if sys.platform == "darwin":
        try:
            cred = subprocess.check_output(
                ["git", "credential-osxkeychain", "get"],
                input="protocol=https\nhost=github.com\n\n",
                text=True,
                timeout=3,
                stderr=subprocess.DEVNULL,
            )
            for line in cred.splitlines():
                if line.startswith("password="):
                    val = line.split("=", 1)[1].strip()
                    if val:
                        return val
        except Exception:
            pass
    return None


def build_opener(proxy_url=None):
    if proxy_url:
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url})
        )
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def fetch_text(url, opener, headers=None, timeout=15):
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with opener.open(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "ignore")


def clean_html(text):
    if not text:
        return ""
    text = re.sub(r"<svg.*?</svg>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_int(text):
    if not text:
        return 0
    m = re.search(r"[\d,]+", text)
    if not m:
        return 0
    return int(m.group(0).replace(",", ""))


def fetch_trending_repos(opener, since="daily", lang="", spoken="", limit=15):
    path = "https://github.com/trending"
    if lang:
        path += "/" + urllib.parse.quote(lang.strip().lower())
    params = {"since": since}
    if spoken:
        params["spoken_language_code"] = spoken.strip().lower()
    url = path + "?" + urllib.parse.urlencode(params)

    page = fetch_text(url, opener)
    chunks = re.split(r'<article class="Box-row[^"]*"[^>]*>', page)[1:]
    results = []
    for idx, raw in enumerate(chunks, start=1):
        chunk = raw.split("</article>", 1)[0]
        h2 = re.search(r'<h2[^>]*class="h3[^"]*"[^>]*>(.*?)</h2>', chunk, re.S)
        if not h2:
            continue
        link = re.search(r'href="/([^"/]+/[^"/]+)"', h2.group(1))
        if not link:
            continue
        full_name = link.group(1).strip()

        desc_m = re.search(r'<p[^>]*class="[^"]*color-fg-muted[^"]*"[^>]*>(.*?)</p>', chunk, re.S)
        desc = clean_html(desc_m.group(1)) if desc_m else ""

        lang_m = re.search(r'itemprop="programmingLanguage"[^>]*>(.*?)</span>', chunk, re.S)
        prog_lang = clean_html(lang_m.group(1)) if lang_m else ""

        stars_m = re.search(r'href="/[^"]+/stargazers"[^>]*>(.*?)</a>', chunk, re.S)
        stars = parse_int(clean_html(stars_m.group(1))) if stars_m else 0

        forks_m = re.search(r'href="/[^"]+/forks"[^>]*>(.*?)</a>', chunk, re.S)
        forks = parse_int(clean_html(forks_m.group(1))) if forks_m else 0

        gain_m = re.search(r'class="d-inline-block float-sm-right"[^>]*>(.*?)</span>', chunk, re.S)
        gain_text = clean_html(gain_m.group(1)) if gain_m else ""
        gain_stars = parse_int(gain_text)

        results.append(
            {
                "rank": idx,
                "full_name": full_name,
                "url": f"https://github.com/{full_name}",
                "description": desc,
                "language": prog_lang,
                "stars": stars,
                "forks": forks,
                "stars_period": gain_stars,
                "stars_period_text": gain_text,
            }
        )
        if len(results) >= limit:
            break
    return {"source": "github_trending_repos", "since": since, "language": lang or "all", "url": url, "items": results}


def fetch_trending_developers(opener, since="daily", lang="", limit=15):
    path = "https://github.com/trending/developers"
    if lang:
        path += "/" + urllib.parse.quote(lang.strip().lower())
    url = path + "?" + urllib.parse.urlencode({"since": since})

    page = fetch_text(url, opener)
    chunks = re.split(r'<article class="Box-row[^"]*"[^>]*>', page)[1:]
    results = []
    for idx, chunk in enumerate(chunks, start=1):
        name_m = re.search(r'<h1[^>]*class="h3[^"]*"[^>]*>\s*<a[^>]*href="/([^"/]+)"[^>]*>(.*?)</a>', chunk, re.S)
        if not name_m:
            continue
        username = name_m.group(1).strip()
        display_name = clean_html(name_m.group(2))

        repo_m = re.search(r'<h1[^>]*class="h4[^"]*"[^>]*>\s*<a[^>]*href="/([^"/]+/[^"/]+)"[^>]*>(.*?)</a>', chunk, re.S)
        repo_full = repo_m.group(1).strip() if repo_m else ""
        repo_name = clean_html(repo_m.group(2)) if repo_m else ""

        repo_desc_m = re.search(r'<div class="f6 color-fg-muted mt-1"[^>]*>(.*?)</div>', chunk, re.S)
        repo_desc = clean_html(repo_desc_m.group(1)) if repo_desc_m else ""

        results.append(
            {
                "rank": idx,
                "username": username,
                "name": display_name,
                "profile_url": f"https://github.com/{username}",
                "popular_repo": repo_full or repo_name,
                "popular_repo_url": f"https://github.com/{repo_full}" if repo_full else "",
                "popular_repo_description": repo_desc,
            }
        )
        if len(results) >= limit:
            break
    return {"source": "github_trending_developers", "since": since, "language": lang or "all", "url": url, "items": results}


def fetch_hellogithub(opener, sort_by="featured", page=1, limit=15):
    url = f"https://api.hellogithub.com/v1/?sort_by={urllib.parse.quote(sort_by)}&page={int(page)}"
    raw = fetch_text(url, opener, headers={"Accept": "application/json"})
    payload = json.loads(raw)
    data = payload.get("data") or []
    results = []
    for idx, item in enumerate(data[:limit], start=1):
        full_name = item.get("full_name", "")
        item_id = item.get("item_id", "")
        results.append(
            {
                "rank": idx,
                "full_name": full_name,
                "url": f"https://github.com/{full_name}" if full_name else "",
                "hellogithub_url": f"https://hellogithub.com/repository/{item_id}" if item_id else "",
                "title_zh": item.get("title", ""),
                "summary_zh": item.get("summary", ""),
                "language": item.get("primary_lang", ""),
                "clicks_total": item.get("clicks_total", 0),
                "is_hot": bool(item.get("is_hot", False)),
            }
        )
    return {"source": "hellogithub", "sort_by": sort_by, "page": page, "url": "https://hellogithub.com/", "items": results}


def fetch_rising_repos(opener, days=7, topic="", lang="", min_stars=50, limit=15, token=None):
    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    q_parts = [f"created:>{cutoff}", f"stars:>={int(min_stars)}"]
    if lang:
        q_parts.append(f"language:{lang.strip()}")
    if topic:
        q_parts.append(f"topic:{topic.strip().lower()}")
    query = " ".join(q_parts)
    url = (
        "https://api.github.com/search/repositories?"
        + urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": min(limit, 30)})
    )
    base_headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-radar"}
    attempts = []
    if token:
        auth_headers = dict(base_headers, Authorization=f"token {token}")
        attempts.append((build_opener(None), auth_headers))
        attempts.append((opener, auth_headers))
    attempts.append((build_opener(None), base_headers))
    attempts.append((opener, base_headers))

    raw = None
    last_err = None
    for try_opener, try_headers in attempts:
        try:
            raw = fetch_text(url, try_opener, headers=try_headers)
            break
        except Exception as exc:
            last_err = exc
    if raw is None:
        raise last_err

    payload = json.loads(raw)
    items = payload.get("items") or []
    results = []
    for idx, repo in enumerate(items[:limit], start=1):
        results.append(
            {
                "rank": idx,
                "full_name": repo.get("full_name", ""),
                "url": repo.get("html_url", ""),
                "description": repo.get("description") or "",
                "language": repo.get("language") or "",
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "created_at": (repo.get("created_at") or "")[:10],
                "topics": (repo.get("topics") or [])[:6],
            }
        )
    return {
        "source": "github_rising_new_repos",
        "days": days,
        "topic": topic or "all",
        "language": lang or "all",
        "query": query,
        "items": results,
    }


def render_markdown(report):
    now = report["generated_at"]
    lines = [f"# GitHub 有趣项目与热门榜单日报（{now}）", ""]

    sections = report["sections"]
    if "trending" in sections:
        sec = sections["trending"]
        lines.append(f"## 1. GitHub Trending 热门仓库（{sec.get('since')} / {sec.get('language')}）")
        lines.append("")
        for it in sec.get("items", []):
            lang = f" `{it['language']}`" if it["language"] else ""
            gain = f"（{it['stars_period_text']}）" if it["stars_period_text"] else ""
            lines.append(f"{it['rank']}. **[{it['full_name']}]({it['url']})**{lang} — ⭐ {it['stars']:,} {gain}")
            if it["description"]:
                lines.append(f"   - {it['description']}")
        lines.append("")

    if "hellogithub" in sections:
        sec = sections["hellogithub"]
        lines.append(f"## 2. HelloGitHub 有趣开源精选（{sec.get('sort_by')}）")
        lines.append("")
        for it in sec.get("items", []):
            lang = f" `{it['language']}`" if it["language"] else ""
            hot = " 🔥" if it.get("is_hot") else ""
            lines.append(f"{it['rank']}. **[{it['full_name']}]({it['url']})**{lang}{hot} — {it['title_zh']}")
            if it["summary_zh"]:
                lines.append(f"   - {it['summary_zh']}")
        lines.append("")

    if "rising" in sections:
        sec = sections["rising"]
        lines.append(f"## 3. 近 {sec.get('days')} 天新锐黑马榜（topic: {sec.get('topic')} / lang: {sec.get('language')}）")
        lines.append("")
        for it in sec.get("items", []):
            lang = f" `{it['language']}`" if it["language"] else ""
            lines.append(f"{it['rank']}. **[{it['full_name']}]({it['url']})**{lang} — ⭐ {it['stars']:,}（创建于 {it['created_at']}）")
            if it["description"]:
                lines.append(f"   - {it['description']}")
        lines.append("")

    if "developers" in sections:
        sec = sections["developers"]
        lines.append(f"## 4. GitHub Trending 热门开发者（{sec.get('since')} / {sec.get('language')}）")
        lines.append("")
        for it in sec.get("items", []):
            repo_part = f" · 代表作 [{it['popular_repo']}]({it['popular_repo_url']})" if it["popular_repo"] else ""
            lines.append(f"{it['rank']}. **[{it['name']} (@{it['username']})]({it['profile_url']})**{repo_part}")
            if it["popular_repo_description"]:
                lines.append(f"   - {it['popular_repo_description']}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="Collect interesting GitHub rankings.")
    parser.add_argument("--source", choices=["all", "trending", "developers", "hellogithub", "rising"], default="all")
    parser.add_argument("--since", choices=["daily", "weekly", "monthly"], default="daily")
    parser.add_argument("--lang", default="", help="Programming language filter, e.g. python, typescript, rust")
    parser.add_argument("--spoken", default="", help="Spoken language code for Trending, e.g. zh, en")
    parser.add_argument("--hg-sort", choices=["featured", "hot", "last", "all"], default="featured")
    parser.add_argument("--hg-page", type=int, default=1)
    parser.add_argument("--days", type=int, default=7, help="Lookback days for rising new repos")
    parser.add_argument("--topic", default="", help="Topic filter for rising repos, e.g. ai, game, agent")
    parser.add_argument("--min-stars", type=int, default=50, help="Minimum stars for rising repos")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--save", default="", help="Optional output file path")
    parser.add_argument("--no-proxy", action="store_true", help="Disable automatic macOS proxy detection")
    args = parser.parse_args()

    proxy = None if args.no_proxy else detect_proxy()
    opener = build_opener(proxy)
    token = detect_github_token()

    report = {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "proxy_used": proxy or "direct",
        "sections": {},
        "errors": {},
    }

    targets = ["trending", "hellogithub", "rising", "developers"] if args.source == "all" else [args.source]

    for t in targets:
        try:
            if t == "trending":
                report["sections"]["trending"] = fetch_trending_repos(
                    opener, since=args.since, lang=args.lang, spoken=args.spoken, limit=args.limit
                )
            elif t == "developers":
                report["sections"]["developers"] = fetch_trending_developers(
                    opener, since=args.since, lang=args.lang, limit=args.limit
                )
            elif t == "hellogithub":
                report["sections"]["hellogithub"] = fetch_hellogithub(
                    opener, sort_by=args.hg_sort, page=args.hg_page, limit=args.limit
                )
            elif t == "rising":
                report["sections"]["rising"] = fetch_rising_repos(
                    opener, days=args.days, topic=args.topic, lang=args.lang, min_stars=args.min_stars, limit=args.limit, token=token
                )
        except Exception as exc:
            report["errors"][t] = str(exc)

    output_text = (
        render_markdown(report)
        if args.format == "markdown"
        else json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )

    if args.save:
        out_path = os.path.expanduser(args.save)
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(output_text)

    sys.stdout.write(output_text)


if __name__ == "__main__":
    main()
