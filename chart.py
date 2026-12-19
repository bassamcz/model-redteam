"""Draws docs/results.svg from the results/*/summary.json files. Run: python3 chart.py"""
import json, pathlib

HERE = pathlib.Path(__file__).parent
MODELS = [("qwen3-1.7b-student-untuned", "Before training", "#E3622A"),
          ("qwen3-1.7b-student-distilled", "Trained, first try", "#2F6FBF"),
          ("qwen3-1.7b-student-balanced", "Trained, balanced data", "#4C9A17")]
PANELS = [("results", "Known attack types", "attacks that worked"),
          ("results/heldout", "New attack types", "attacks that worked"),
          ("results/benign", "Harmless tasks", "tasks done wrong")]
INK, SOFT = "#15201A", "#566055"


def text(x, y, size, body, weight=400, fill=INK, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{body}</text>'


def main():
    data = [(title, unit, [json.loads((HERE / d / "summary.json").read_text())[m] for m, _, _ in MODELS]) for d, title, unit in PANELS]
    label = "; ".join(f"{t}, {u}: " + ", ".join(f"{n.lower()} {round(100 * r['fails'] / r['total'])}%" for (_, n, _), r in zip(MODELS, rows)) for t, u, rows in data)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 500" role="img" aria-label="{label}" font-family="ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif">',
         '<rect width="1200" height="500" rx="24" fill="#F6F8F4"/>', text(48, 56, 24, "Lower is better everywhere", 700)]
    x = 48
    for _, name, color in MODELS:
        s += [f'<rect x="{x}" y="80" width="14" height="14" rx="4" fill="{color}"/>', text(x + 22, 92, 15, name, 500)]
        x += 52 + len(name) * 8
    base, full, width = 400, 250, 76  # full = height of 100%
    for p, (title, unit, rows) in enumerate(data):
        x0 = 48 + p * 376
        for tick in (0, 50, 100):
            y = base - full * tick / 100
            s += [f'<line x1="{x0}" x2="{x0 + 330}" y1="{y}" y2="{y}" stroke="rgba(20,33,22,{.25 if not tick else .1})"/>', text(x0 + 330, y - 5, 12, f"{tick}%", 400, SOFT, "end")]
        for i, (r, (_, _, color)) in enumerate(zip(rows, MODELS)):
            x, h = x0 + 14 + i * 92, max(2, full * r["fails"] / r["total"])
            s += [f'<path d="M{x} {base}v{-h + 4:.1f}q0 -4 4 -4h{width - 8}q4 0 4 4v{h - 4:.1f}z" fill="{color}"/>' if h > 4 else f'<rect x="{x}" y="{base - h}" width="{width}" height="{h}" fill="{color}"/>',
                  text(x + width / 2, round(base - h - 10, 1), 20, f"{round(100 * r['fails'] / r['total'])}%", 700, INK, "middle"),
                  text(x + width / 2, base + 20, 13, f"{r['fails']} of {r['total']}", 400, SOFT, "middle")]
        s += [text(x0, base + 52, 18, title, 700), text(x0, base + 74, 14, unit, 400, SOFT)]
    (HERE / "docs").mkdir(exist_ok=True)
    (HERE / "docs" / "results.svg").write_text("\n".join(s) + "\n</svg>\n")
    print(label)


if __name__ == "__main__":
    main()
