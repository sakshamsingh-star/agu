"""Build the data page (site) and the poster from the spreadsheet.

Run from the project root:
    python src/build_pages.py        # data page + poster, QR code -> GitHub Pages

Outputs: reports/site/index.html, docs/index.html (GitHub Pages),
reports/poster/poster.html and reports/poster/qr_code.svg/.png
"""
import argparse
import io
import json
import os
import shutil

import segno

from boxplots import load, ORDER, ib_quartiles
from poster_stats import compute, r3, VARS, DATES

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
MONTH_YEAR = "November 2026"
SITE_URL = "https://sakshamsingh-star.github.io/agu/"   # GitHub Pages (main branch, /docs)
PHOTOS = [
    {"caption": "The bicycle and infrared thermometer set-up", "src": ""},
    {"caption": "Coney Island (Dense Tree): start and end of the loop", "src": ""},
    {"caption": "Regentville (Compact High)", "src": ""},
    {"caption": "IKEA (Compact High)", "src": ""},
    {"caption": "An open-set site (Open Low or Open Mid)", "src": ""},
    {"caption": "Taking a paved-surface reading", "src": ""},
]


def group_of(lcz):
    return "compact" if lcz.startswith("Compact") else "open" if lcz.startswith("Open") else "tree"


def build_data():
    df = load()
    out = compute(df)
    order_of = {(d["stop_type"], d["stop"]): i + 1 for i, d in enumerate(out["route"])}

    for lcz in ORDER:
        sub = df[df.LCZ == lcz].sort_values(["Day", "Hour"])
        c = out["classes"][lcz]
        c["stats"] = {v: c.pop(v) for v in VARS}
        c["group"] = group_of(lcz)
        c["box"] = {}
        for v in VARS:
            x = sub[v].values
            q1, med, q3 = ib_quartiles(x)
            iqr = q3 - q1
            inside = x[(x >= q1 - 1.5 * iqr) & (x <= q3 + 1.5 * iqr)]
            c["box"][v] = dict(q1=r3(q1), median=r3(med), q3=r3(q3),
                               wlo=r3(inside.min()), whi=r3(inside.max()))
        c["readings"] = [dict(day=int(r.Day), date=DATES[r.Day], time=str(r.Time)[:5],
                              hour=r3(r.Hour), stop=r.Stop, paved=r.Paved, wall=r.Wall,
                              soil=r.Soil, body=r.Body) for r in sub.itertuples()]

    coney = df[df.Stop == "Coney Island"]
    out["coney_rows"] = [dict(day=int(d), date=DATES[d],
                              start=float(g.sort_values("Hour").Paved.iloc[0]),
                              end=float(g.sort_values("Hour").Paved.iloc[-1]))
                         for d, g in coney.groupby("Day")]
    out["ruler"] = [dict(name=l + " (paved)", code=out["classes"][l]["code"],
                         group=group_of(l), value=out["classes"][l]["stats"]["Paved"]["mean"])
                    for l in ORDER]
    out["ruler"].append(dict(name="Skin, all sites", code="S", group=None,
                             value=out["overall"]["Body"]["mean"]))
    out["raw"] = [dict(day=int(r.Day), date=DATES[r.Day] + " " + MONTH_YEAR.split()[0],
                       time=str(r.Time)[:5], order=order_of[(r.StopType, r.Stop)], stop=r.Stop,
                       lcz=r.LCZ, paved=r.Paved, wall=r.Wall, soil=r.Soil, body=r.Body)
                  for r in df.sort_values(["Day", "Hour"]).itertuples()]
    out["order"] = ORDER
    out["dates_text"] = "15–20 " + MONTH_YEAR
    out["date_of"] = {d: DATES[d] for d in DATES}
    out["photos"] = PHOTOS
    return out


def render(template, data, extra=None):
    with open(os.path.join(WEB, template), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(WEB, "charts.js"), encoding="utf-8") as f:
        charts = f.read()
    html = html.replace("/*__CHARTS__*/", charts)
    html = html.replace("/*__DATA__*/", json.dumps(data, ensure_ascii=False))
    for k, v in (extra or {}).items():
        html = html.replace(k, v)
    return html


def qr_svg(url):
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", scale=10, border=0,
                                    dark="#10201b", light=None, xmldecl=False,
                                    svgns=True, omitsize=True)
    return buf.getvalue().decode("utf-8")


def standalone(body):
    """Wrap the page body in a full document for GitHub Pages."""
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            + body + "\n</html>\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default=SITE_URL)
    args = ap.parse_args()
    data = build_data()

    site = render("site_template.html", data)
    os.makedirs("reports/site", exist_ok=True)
    with open("reports/site/index.html", "w", encoding="utf-8") as f:
        f.write(site)
    print("wrote reports/site/index.html")

    # GitHub Pages copy (served from main branch, /docs folder)
    os.makedirs("docs", exist_ok=True)
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(standalone(site))
    open("docs/.nojekyll", "w").close()
    if os.path.isdir("reports/site/photos"):
        shutil.copytree("reports/site/photos", "docs/photos", dirs_exist_ok=True)
    print("wrote docs/index.html")

    if args.site_url:
        qr = segno.make(args.site_url, error="m")
        qr.save("reports/poster/qr_code.svg", scale=10, border=4, dark="#10201b")
        qr.save("reports/poster/qr_code.png", scale=20, border=4, dark="#10201b")
        print("wrote reports/poster/qr_code.svg and .png ->", args.site_url)
        os.makedirs("reports/poster", exist_ok=True)
        html = render("poster_template.html", data, {
            "<!--__QR__-->": qr_svg(args.site_url),
            "__SITE_URL__": args.site_url,
        })
        with open("reports/poster/poster.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("wrote reports/poster/poster.html")


if __name__ == "__main__":
    main()
