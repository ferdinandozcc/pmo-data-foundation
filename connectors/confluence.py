"""Publish an approved steering pack to a Confluence Cloud page (REST API v2).

    python -m connectors.confluence packs/2026-12-08.md     # needs JIRA_* variables (same Atlassian site)

Runs only after a pack is merged, i.e. after a person approved the pull request. One page per pack,
titled "Steering pack <date>"; publishing the same pack again updates the page instead of duplicating it.
"""
from __future__ import annotations

import html
import os
import re
import sys
from pathlib import Path

from . import jira
from .http import JsonClient


def md_to_storage(md: str) -> str:
    """Markdown subset -> Confluence storage format (headings, lists, tables, bold, paragraphs)."""
    out: list[str] = []
    table: list[str] = []
    in_list = False

    def inline(s: str) -> str:
        s = html.escape(s)
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def flush_table() -> None:
        rows = [r for r in table if not re.match(r"^\|\s*-", r)]
        if rows:
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            head = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in cells[1:])
            out.append(f"<table><tbody><tr>{head}</tr>{body}</tbody></table>")
        table.clear()

    for line in md.splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            flush_table()
        if re.match(r"^\s*[-*] ", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line.strip()[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        m = re.match(r"^(#{1,4}) (.*)", line)
        if m:
            out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if table:
        flush_table()
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def publish(c: JsonClient, space_key: str, title: str, markdown: str) -> dict:
    space = c.get(f"/wiki/api/v2/spaces?keys={space_key}")["results"][0]
    body = {"representation": "storage", "value": md_to_storage(markdown)}
    found = c.get(f"/wiki/api/v2/pages?space-id={space['id']}&title={title.replace(' ', '%20')}")["results"]
    if found:
        page = c.get(f"/wiki/api/v2/pages/{found[0]['id']}")
        return c.put(f"/wiki/api/v2/pages/{page['id']}", {
            "id": page["id"], "status": "current", "title": title, "body": body,
            "version": {"number": page["version"]["number"] + 1, "message": "Updated from pmo-data-foundation"}})
    return c.post("/wiki/api/v2/pages", {"spaceId": space["id"], "status": "current", "title": title, "body": body})


def main(path: str) -> None:
    md = Path(path).read_text()
    title = f"Steering pack {Path(path).stem}"
    page = publish(jira.client(), os.environ.get("CONFLUENCE_SPACE", "PMO"), title, md)
    base = os.environ["JIRA_BASE_URL"].rstrip("/")
    print(f"published: {base}/wiki{page.get('_links', {}).get('webui', '')}")


if __name__ == "__main__":
    main(sys.argv[1])
