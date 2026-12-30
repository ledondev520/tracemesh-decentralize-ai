#!/usr/bin/env python3
"""Generate deterministic architecture and benchmark SVG/PNG assets.

PNG export uses Pillow only at build time. The runtime protocol and verifier have
no third-party dependencies.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "article" / "assets"
RESULTS = ROOT / "results" / "benchmark_results.json"
BG = "#0b1220"
PANEL = "#111c31"
TEXT = "#ecf3ff"
MUTED = "#a9b8d4"
CYAN = "#58d5ff"
GREEN = "#61e294"
AMBER = "#f1c75b"
RED = "#f27878"
GRID = "#2b3a58"


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def architecture_svg() -> str:
    nodes = [
        (40, 120, 180, 86, "Request + model", "content addressed"),
        (280, 120, 180, 86, "Three workers", "private inference"),
        (520, 120, 180, 86, "Commit phase", "bound to 6 fields"),
        (760, 120, 180, 86, "Reveal + verify", "raw output stays private"),
        (1000, 120, 180, 86, "2-of-3 quorum", "exact digest agreement"),
        (1240, 120, 180, 86, "Redacted receipt", "scores + digests only"),
        (1480, 120, 180, 86, "Merkle manifest", "offline proof + leaf count"),
    ]
    lines = []
    for index in range(len(nodes) - 1):
        x1 = nodes[index][0] + nodes[index][2]
        y = nodes[index][1] + nodes[index][3] // 2
        x2 = nodes[index + 1][0]
        lines.append(f'<path d="M{x1} {y} L{x2 - 14} {y}" stroke="{CYAN}" stroke-width="3" fill="none" marker-end="url(#arrow)"/>')
    node_markup = []
    for x, y, width, height, title, subtitle in nodes:
        node_markup.append(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="14" fill="{PANEL}" stroke="{CYAN}" stroke-width="2"/>'
            f'<text x="{x + 16}" y="{y + 34}" fill="{TEXT}" font-size="20" font-family="Arial, sans-serif" font-weight="700">{esc(title)}</text>'
            f'<text x="{x + 16}" y="{y + 63}" fill="{MUTED}" font-size="15" font-family="Arial, sans-serif">{esc(subtitle)}</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1700" height="360" viewBox="0 0 1700 360">
<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="{CYAN}"/></marker></defs>
<rect width="1700" height="360" fill="{BG}"/>
<text x="40" y="55" fill="{TEXT}" font-size="30" font-family="Arial, sans-serif" font-weight="700">TraceMesh v2 evidence path</text>
<text x="40" y="84" fill="{MUTED}" font-size="17" font-family="Arial, sans-serif">A request-bound commit-reveal flow that emits a redacted receipt and independently checkable Merkle proofs</text>
{''.join(lines)}
{''.join(node_markup)}
<text x="40" y="285" fill="{GREEN}" font-size="17" font-family="Arial, sans-serif">Commitment fields: provider_id · request_digest · model_digest · epoch · nonce · output_digest</text>
<text x="40" y="315" fill="{MUTED}" font-size="16" font-family="Arial, sans-serif">The receipt contains no prompt, raw output, or private worker metadata.</text>
</svg>'''


def benchmark_svg(rows: list[dict[str, object]]) -> str:
    width, height = 1200, 720
    left, top, chart_w, chart_h = 90, 135, 730, 450
    max_ms = max(float(row["median_ms"]) for row in rows) * 1.35
    labels = {"honest_3_of_3": "Honest 3/3", "one_byzantine_2_of_3": "One Byzantine", "two_colluding_byzantine_2_of_3": "Two colluding"}
    colors = [GREEN, CYAN, RED]
    markup = [f'<rect width="{width}" height="{height}" fill="{BG}"/>',
              f'<text x="50" y="55" fill="{TEXT}" font-size="30" font-family="Arial, sans-serif" font-weight="700">1,000-request TraceMesh v2 benchmark</text>',
              f'<text x="50" y="87" fill="{MUTED}" font-size="17" font-family="Arial, sans-serif">Median local protocol time and false-accept outcome across three 2-of-3 scenarios</text>']
    for tick in range(6):
        value = max_ms * tick / 5
        y = top + chart_h - chart_h * tick / 5
        markup.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + chart_w}" y2="{y:.1f}" stroke="{GRID}"/>')
        markup.append(f'<text x="{left - 12}" y="{y + 6:.1f}" text-anchor="end" fill="{MUTED}" font-size="14" font-family="Arial, sans-serif">{value:.3f} ms</text>')
    slot = chart_w / len(rows)
    bar_w = 120
    for index, row in enumerate(rows):
        x = left + slot * index + (slot - bar_w) / 2
        value = float(row["median_ms"])
        bar_h = chart_h * value / max_ms
        y = top + chart_h - bar_h
        color = colors[index]
        markup.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="8" fill="{color}"/>')
        markup.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 12:.1f}" text-anchor="middle" fill="{TEXT}" font-size="16" font-family="Arial, sans-serif">{value:.4f} ms</text>')
        markup.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + chart_h + 32}" text-anchor="middle" fill="{TEXT}" font-size="15" font-family="Arial, sans-serif">{labels[row["case"]]}</text>')
        markup.append(f'<text x="{x + bar_w / 2:.1f}" y="{top + chart_h + 56}" text-anchor="middle" fill="{RED if row["false_accept"] else GREEN}" font-size="14" font-family="Arial, sans-serif">false accepts: {row["false_accept"]}</text>')
    markup.extend([
        f'<rect x="875" y="150" width="270" height="190" rx="14" fill="{PANEL}" stroke="{GRID}"/>',
        f'<text x="905" y="190" fill="{TEXT}" font-size="20" font-family="Arial, sans-serif" font-weight="700">What the chart proves</text>',
        f'<text x="905" y="225" fill="{GREEN}" font-size="16" font-family="Arial, sans-serif">1,000 / 1,000 accepted</text>',
        f'<text x="905" y="255" fill="{MUTED}" font-size="15" font-family="Arial, sans-serif">one bad worker is tolerated</text>',
        f'<text x="905" y="292" fill="{RED}" font-size="16" font-family="Arial, sans-serif">1,000 false accepts</text>',
        f'<text x="905" y="322" fill="{MUTED}" font-size="15" font-family="Arial, sans-serif">two colluding workers win</text>',
        f'<text x="50" y="665" fill="{MUTED}" font-size="15" font-family="Arial, sans-serif">Timing includes commitment creation, reveal verification, grouping, quorum, and score aggregation. It excludes inference, network, and settlement.</text>',
    ])
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="720" viewBox="0 0 1200 720">' + ''.join(markup) + '</svg>'


def draw_png(svg_kind: str, rows: list[dict[str, object]], path: Path) -> None:
    image = Image.new("RGB", (1700, 360) if svg_kind == "architecture" else (1200, 720), BG)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    bold = font
    if svg_kind == "architecture":
        draw.text((40, 35), "TraceMesh v2 evidence path", fill=TEXT, font=bold)
        draw.text((40, 62), "Request-bound commit-reveal to redacted receipt and Merkle proofs", fill=MUTED, font=font)
        nodes = ["Request + model", "Three workers", "Commit phase", "Reveal + verify", "2-of-3 quorum", "Redacted receipt", "Merkle manifest"]
        for index, label in enumerate(nodes):
            x = 40 + index * 240
            draw.rounded_rectangle((x, 120, x + 180, 206), radius=14, fill=PANEL, outline=CYAN, width=2)
            draw.text((x + 16, 145), label, fill=TEXT, font=bold)
            if index < len(nodes) - 1:
                draw.line((x + 180, 163, x + 226, 163), fill=CYAN, width=3)
                draw.polygon([(x + 226, 163), (x + 216, 157), (x + 216, 169)], fill=CYAN)
        draw.text((40, 280), "Fields: provider_id + request_digest + model_digest + epoch + nonce + output_digest", fill=GREEN, font=font)
        draw.text((40, 310), "No prompt, raw output, or private metadata is stored in the receipt.", fill=MUTED, font=font)
    else:
        draw.text((50, 35), "1,000-request TraceMesh v2 benchmark", fill=TEXT, font=bold)
        draw.text((50, 65), "Median local protocol time and false-accept outcome", fill=MUTED, font=font)
        left, top, chart_w, chart_h = 90, 135, 730, 450
        max_ms = max(float(row["median_ms"]) for row in rows) * 1.35
        colors = [GREEN, CYAN, RED]
        labels = ["Honest 3/3", "One Byzantine", "Two colluding"]
        for tick in range(6):
            y = top + chart_h - chart_h * tick / 5
            draw.line((left, y, left + chart_w, y), fill=GRID, width=1)
        slot = chart_w / len(rows)
        for index, row in enumerate(rows):
            x = int(left + slot * index + (slot - 120) / 2)
            value = float(row["median_ms"])
            bar_h = int(chart_h * value / max_ms)
            y = top + chart_h - bar_h
            draw.rounded_rectangle((x, y, x + 120, top + chart_h), radius=8, fill=colors[index])
            draw.text((x + 20, y - 20), f"{value:.4f} ms", fill=TEXT, font=font)
            draw.text((x + 20, top + chart_h + 30), labels[index], fill=TEXT, font=font)
            draw.text((x + 20, top + chart_h + 52), f"false accepts: {row['false_accept']}", fill=RED if row["false_accept"] else GREEN, font=font)
        draw.rounded_rectangle((875, 150, 1145, 340), radius=14, fill=PANEL, outline=GRID)
        draw.text((905, 180), "What the chart proves", fill=TEXT, font=bold)
        draw.text((905, 220), "1000/1000 accepted", fill=GREEN, font=font)
        draw.text((905, 250), "one bad worker tolerated", fill=MUTED, font=font)
        draw.text((905, 285), "1000 false accepts", fill=RED, font=font)
        draw.text((905, 315), "two colluding workers win", fill=MUTED, font=font)
        draw.text((50, 670), "Includes commitments, reveal verification, grouping, quorum, and scores. Excludes inference and settlement.", fill=MUTED, font=font)
    image.save(path, format="PNG", optimize=False)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    rows = json.loads(RESULTS.read_text(encoding="utf-8"))["rows"]
    (ASSETS / "architecture.svg").write_text(architecture_svg(), encoding="utf-8")
    (ASSETS / "benchmark_comparison.svg").write_text(benchmark_svg(rows), encoding="utf-8")
    draw_png("architecture", rows, ASSETS / "architecture.png")
    draw_png("benchmark", rows, ASSETS / "benchmark_comparison.png")
    print(f"generated {len(list(ASSETS.iterdir()))} assets in {ASSETS}")


if __name__ == "__main__":
    main()
