import argparse
import csv
import json
from html import escape
from math import cos, sin, tau
import requests

from llm.local import analyze
from search.records import ROOT, SOURCES, investigate


def dot(graph):
    def quote(value):
        return json.dumps(value, ensure_ascii=False)

    lines = ["graph profiles {"]
    for node in graph["nodes"]:
        label = " ".join([node["id"], node["name"], node["username"]])
        lines.append(f'  {node["id"]} [label={quote(label)}];')
    for edge in graph["edges"]:
        label = quote(", ".join(edge["reasons"]))
        lines.append(f'  {edge["from"]} -- {edge["to"]} [label={label}];')
    return "\n".join(lines + ["}"])


def render(graph):
    count = len(graph["nodes"])
    radius = max(230, count * 23)
    center = radius + 180
    points = {}
    labels, links = [], []
    for index, n in enumerate(graph["nodes"]):
        angle = tau * index / count
        x, y = center + radius * cos(angle), center + radius * sin(angle)
        points[n["id"]] = (x, y)
        title = escape(n["username"] or n["name"])
        labels.append(f'<g transform="translate({x},{y})"><title>{title}</title>'
                      f'<rect x="-69" y="-26" width="138" height="52" rx="9" fill="#18455a"/>'
                      f'<text y="-5">{n["id"]}</text><text y="14">{escape((n["username"] or n["name"])[:16])}</text></g>')
    for edge in graph["edges"]:
        x, y = points[edge["from"]]
        u, v = points[edge["to"]]
        reason = escape(", ".join(edge["reasons"]))
        links.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}"><title>{reason}</title></line>')
    return ('<!doctype html><meta charset="utf-8"><title>Mentalist</title>'
            '<style>body{background:#091923}text{fill:white;text-anchor:middle;font:13px sans-serif}'
            'line{stroke:#60b7ad;stroke-width:3}line:hover{stroke:orange;stroke-width:7}</style>'
            f'<svg width="{2*center}" height="{2*center}">' + "".join(links + labels) + '</svg>')


def main():
    parser = argparse.ArgumentParser(description="Search local exports")
    parser.add_argument("--name", default="")
    parser.add_argument("--username", default="")
    parser.add_argument("--source", choices=("all", *SOURCES), default="all")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--graph", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--question", default="")
    args = parser.parse_args()
    if args.question and not args.model:
        parser.error("--question requires --model")
    try:
        graph = investigate(ROOT / ("examples" if args.demo else "private"),
                            args.name, args.username, args.source)
        if not graph["loaded"]:
            parser.error("No CSV files found. Add exports to private/ or use --demo.")
        print(json.dumps(graph, ensure_ascii=False, indent=2))
        if args.graph:
            folder = ROOT / "private"
            folder.mkdir(exist_ok=True)
            (folder / "graph.dot").write_text(dot(graph), encoding="utf-8")
            (folder / "graph.html").write_text(render(graph), encoding="utf-8")
        if args.model:
            print(analyze(graph, args.model, args.question))
    except (ValueError, OSError, csv.Error, requests.RequestException) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
