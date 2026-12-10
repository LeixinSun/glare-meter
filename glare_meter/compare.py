"""Print a Markdown table comparing measurements.

usage: python compare.py a.json b.json [...]
The first file is the baseline; later columns show the change against it.
"""
import json
import sys

ROWS = [
    ("als_lux_mean", "环境光（约 lux）"),
    ("n_light_sources", "强光源个数"),
    ("clipped_pct", "过曝面积 %"),
    ("clipped_pct_upper_half", "上半画面过曝 %"),
    ("contrast_p995_over_median", "亮度对比 ×"),
    ("glare_index_rel", "相对眩光指数"),
]


def fmt(v, base):
    if v is None:
        return "—"
    if base in (None, 0) or v == base:
        return f"{v}"
    return f"{v}（{(v - base) / base * 100:+.0f}%）"


def main():
    runs = [json.load(open(p)) for p in sys.argv[1:]]
    if not runs:
        sys.exit(__doc__)
    print("| 指标 | " + " | ".join(r["label"] for r in runs) + " |")
    print("|---" * (len(runs) + 1) + "|")
    for key, name in ROWS:
        base = runs[0].get(key)
        cells = [fmt(r.get(key), base if i else None) for i, r in enumerate(runs)]
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
