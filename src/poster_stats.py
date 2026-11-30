"""Compute every number used on the poster and the data page.

Run from the project root:  python src/poster_stats.py
Output: reports/poster_stats.json and reports/data_long.csv (cleaned, all 84 rows).
"""
import json

import numpy as np
import pandas as pd
from scipy import stats

from boxplots import load, ORDER, ib_quartiles

VARS = ["Paved", "Wall", "Soil", "Body"]
LCZ_CODE = {"Compact High": "1", "Compact Mid": "2", "Compact Low": "3",
            "Open High": "4", "Open Mid": "5", "Open Low": "6",
            "Dense Tree": "A"}
DATES = {1: "15", 2: "16", 3: "17", 4: "18", 5: "19", 6: "20"}


def r3(x):
    return float(np.round(x, 3))


def welch_ci(a, b, conf=0.95):
    a, b = np.asarray(a), np.asarray(b)
    diff = a.mean() - b.mean()
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    dof = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    t = stats.t.ppf(0.5 + conf / 2, dof)
    sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1))
                 / (len(a) + len(b) - 2))
    return dict(diff=r3(diff), lo=r3(diff - t * se), hi=r3(diff + t * se),
                d=r3(diff / sp), p=float(stats.ttest_ind(a, b, equal_var=False).pvalue))


def compute(df):
    df["Date"] = df["Day"].map(DATES)
    out = {"n": int(len(df)), "classes": {}, "contrasts": {}, "route": [],
           "time": {}, "repeatability": {}, "surface_corr": {}}

    for lcz in ORDER:
        sub = df[df.LCZ == lcz]
        c = {"code": LCZ_CODE[lcz], "stops": sorted(sub.Stop.unique().tolist()),
             "times": sorted(sub.Time.astype(str).str[:5].unique().tolist())}
        for v in VARS:
            x = sub[v]
            q1, med, q3 = ib_quartiles(x)
            c[v] = dict(mean=r3(x.mean()), sd=r3(x.std()), median=r3(med),
                        q1=r3(q1), q3=r3(q3), min=r3(x.min()), max=r3(x.max()),
                        cv=r3(x.std() / x.mean() * 100))
        c["mean_hour"] = r3(sub.Hour.mean())
        out["classes"][lcz] = c

    for a in ["Compact High", "Compact Low"]:
        for v in ["Paved", "Wall", "Soil", "Body"]:
            out["contrasts"]["%s vs Dense Tree|%s" % (a, v)] = welch_ci(
                df.loc[df.LCZ == a, v], df.loc[df.LCZ == "Dense Tree", v])

    # Route profile: one point per stop, in visiting order
    for (st, _), sub in df.groupby(["StopType", "Stop"]):
        out["route"].append(dict(
            stop_type=st, stop=sub.Stop.iloc[0], lcz=sub.LCZ.iloc[0],
            time=str(sub.Time.iloc[0])[:5], hour=r3(sub.Hour.iloc[0]),
            **{v.lower(): r3(sub[v].mean()) for v in VARS},
            paved_min=r3(sub.Paved.min()), paved_max=r3(sub.Paved.max())))
    out["route"].sort(key=lambda d: d["hour"])

    # Time of day
    coney = df[df.Stop == "Coney Island"]
    lr = stats.linregress(coney.Hour, coney.Paved)
    m = coney.groupby("Hour").Paved.mean()
    out["time"]["coney"] = dict(start=r3(m.iloc[0]), end=r3(m.iloc[1]),
                                rise=r3(m.iloc[1] - m.iloc[0]),
                                r=r3(lr.rvalue), slope=r3(lr.slope),
                                p=float(lr.pvalue),
                                warmer_every_day=bool(all(
                                    d.sort_values("Hour").Paved.diff().iloc[-1] > 0
                                    for _, d in coney.groupby("Day"))))
    for v in VARS:
        res = df[v] - df.groupby("LCZ")[v].transform("mean")
        l2 = stats.linregress(df.Hour, res)
        out["time"][v] = dict(r=r3(l2.rvalue), slope=r3(l2.slope),
                              p=float(l2.pvalue))

    # Repeatability across the six days
    stop_sd = df.groupby(["StopType", "Stop"]).Paved.std()
    day_means = df.groupby("Day").Paved.mean()
    out["repeatability"] = dict(mean_stop_sd=r3(stop_sd.mean()),
                                day_mean_range=r3(day_means.max() - day_means.min()),
                                day_means={DATES[k]: r3(v) for k, v in day_means.items()})

    # Do the surfaces move together? (stop means)
    sm = df.groupby(["StopType", "Stop"])[VARS].mean()
    for a, b in [("Paved", "Wall"), ("Paved", "Soil"), ("Wall", "Soil"),
                 ("Paved", "Body")]:
        out["surface_corr"][a + "-" + b] = r3(sm[a].corr(sm[b]))

    # Variation ratios
    out["cv_all"] = {v: r3(df[v].std() / df[v].mean() * 100) for v in VARS}
    cm = df.groupby("LCZ")[VARS].mean()
    out["range_of_class_means"] = {v: r3(cm[v].max() - cm[v].min()) for v in VARS}
    out["overall"] = {v: dict(mean=r3(df[v].mean()), sd=r3(df[v].std()))
                      for v in VARS}
    return out


def main():
    df = load()
    out = compute(df)
    with open("reports/poster_stats.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    cols = ["Day", "Date", "Time", "Stop", "StopType", "LCZ", "Paved", "Wall",
            "Soil", "Body"]
    df.sort_values(["Day", "Hour"])[cols].to_csv("reports/data_long.csv",
                                                 index=False)
    print(json.dumps({k: out[k] for k in ["contrasts", "time", "repeatability",
                                          "surface_corr", "cv_all",
                                          "range_of_class_means", "overall"]},
                     indent=1))


if __name__ == "__main__":
    main()
