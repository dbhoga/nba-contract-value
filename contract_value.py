import sys
import time
import unicodedata
from datetime import date
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import matplotlib.pyplot as plt

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
BASE = "https://www.basketball-reference.com"
DATA = Path("data")
PROJ_GAMES = 70
MIN_GAMES = 20
MIN_SALARY_FLOOR = 500_000
REPLACEMENT_BPM = -2.0
ONOFF_SHRINK_MIN = 1000
SEASON_MINUTES = 82 * 48
VERDICT_MIN = 3_000_000

WEIGHTS = {
    "bpm": 0.30,
    "ws48": 0.25,
    "on_net": 0.15,
    "onoff_off": 0.15,
    "onoff_def": 0.15,
}
LABELS = {
    "bpm": "Box Plus/Minus",
    "ws48": "Win Shares/48",
    "on_net": "On-court +/- per 100",
    "onoff_off": "On/off offensive rating",
    "onoff_def": "On/off defensive rating",
}


def season_end_year(today=None):
    today = today or date.today()
    return today.year + 1 if today.month >= 10 else today.year


def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    time.sleep(3.5)
    return pd.read_html(StringIO(r.text.replace("<!--", "").replace("-->", "")))


def flatten(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [b if str(a).startswith("Unnamed") or a == b else f"{a} {b}" for a, b in df.columns]
    return df


def cached(path, refresh, loader):
    if path.exists() and not refresh:
        return pd.read_csv(path)
    df = loader()
    DATA.mkdir(exist_ok=True)
    df.to_csv(path, index=False)
    return df


def clean_names(s):
    return s.astype(str).str.replace("*", "", regex=False).str.strip()


def load_salaries(season, refresh):
    def loader():
        df = flatten(fetch(f"{BASE}/contracts/players.html")[0])
        return df[df["Player"].notna() & (df["Player"] != "Player")]
    df = cached(DATA / f"salaries_{season}.csv", refresh, loader)
    label = f"{season - 1}-{str(season)[2:]}"
    col = next(c for c in df.columns if str(c).endswith(label))
    df = df.rename(columns={c: "Tm" for c in df.columns if str(c).endswith("Tm")})
    df["salary"] = pd.to_numeric(df[col].astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")
    df = df.rename(columns={"Tm": "team"}).dropna(subset=["salary"])
    df["Player"] = clean_names(df["Player"])
    df = df.sort_values("salary", ascending=False)
    return df.groupby("Player").agg(salary=("salary", "sum"), team=("team", "first")).reset_index()


def load_advanced(season, refresh):
    def loader():
        df = flatten(fetch(f"{BASE}/leagues/NBA_{season}_advanced.html")[0])
        return df[df["Player"].notna() & (df["Player"] != "Player")]
    df = cached(DATA / f"advanced_{season}.csv", refresh, loader)
    df["Player"] = clean_names(df["Player"])
    team_col = "Team" if "Team" in df.columns else "Tm"
    teams = sorted(t for t in df[team_col].dropna().unique() if not str(t)[0].isdigit() and t != "TOT")
    for c in ["G", "MP", "VORP", "BPM", "WS", "Age"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    stats = df.groupby("Player", sort=False).first()[["Age", "G", "MP", "BPM", "WS", "VORP"]]
    return stats, teams


def parse_onoff(tables):
    df = next(flatten(t) for t in tables if any(str(c).endswith("Split") for c in flatten(t).columns))
    cols = list(df.columns)
    player = next(c for c in cols if str(c).endswith("Player"))
    split = next(c for c in cols if str(c).endswith("Split"))
    mp = next(c for c in cols if str(c).endswith("MP"))
    ortg = [c for c in cols if str(c).endswith("ORtg")]
    df = df[df[split].notna() & (df[split] != "Split")].copy()
    df[player] = df[player].where(df[player].notna() & (df[player] != "")).ffill()
    s = df[split].astype(str).str.lower()
    df["kind"] = np.where(s.str.startswith("on court"), "on", np.where(s.str.contains("off court"), "off", "diff"))
    df = df[df["kind"] != "diff"]
    out = df.pivot_table(index=player, columns="kind", values=[mp, ortg[0], ortg[1]], aggfunc="first")
    res = pd.DataFrame({
        "on_mp": pd.to_numeric(out[(mp, "on")], errors="coerce"),
        "off_mp": pd.to_numeric(out[(mp, "off")], errors="coerce"),
        "on_ortg": pd.to_numeric(out[(ortg[0], "on")], errors="coerce"),
        "off_ortg": pd.to_numeric(out[(ortg[0], "off")], errors="coerce"),
        "on_drtg": pd.to_numeric(out[(ortg[1], "on")], errors="coerce"),
        "off_drtg": pd.to_numeric(out[(ortg[1], "off")], errors="coerce"),
    })
    res.index = clean_names(res.index.to_series())
    return res.reset_index(names="Player")


def load_onoff(season, teams, refresh):
    frames = []
    for i, tm in enumerate(teams, 1):
        path = DATA / f"onoff_{season}_{tm}.csv"
        if not path.exists() or refresh:
            print(f"  on/off {season}: {tm} ({i}/{len(teams)})", flush=True)
        try:
            frames.append(cached(path, refresh, lambda: parse_onoff(fetch(f"{BASE}/teams/{tm}/{season}/on-off/"))))
        except Exception as e:
            print(f"  skipped {tm} {season}: {e}")
    if not frames:
        return pd.DataFrame(columns=["Player", "on_mp", "off_mp", "on_ortg", "off_ortg", "on_drtg", "off_drtg"])
    return pd.concat(frames, ignore_index=True)


def season_data(season, refresh):
    adv, teams = load_advanced(season, refresh)
    onoff = load_onoff(season, teams, refresh)
    return adv.reset_index(), onoff


def combine(adv_frames, onoff_frames):
    adv = pd.concat(adv_frames, ignore_index=True)
    adv["bpm_x_mp"] = adv["BPM"] * adv["MP"]
    a = adv.groupby("Player").agg(Age=("Age", "max"), G=("G", "sum"), MP=("MP", "sum"),
                                  WS=("WS", "sum"), bpm_x_mp=("bpm_x_mp", "sum"))
    a["bpm"] = a["bpm_x_mp"] / a["MP"]
    a["ws48"] = a["WS"] / a["MP"] * 48

    o = pd.concat(onoff_frames, ignore_index=True).dropna(subset=["on_mp", "off_mp"])
    for c in ["ortg", "drtg"]:
        o[f"on_{c}_w"] = o[f"on_{c}"] * o["on_mp"]
        o[f"off_{c}_w"] = o[f"off_{c}"] * o["off_mp"]
    g = o.groupby("Player")[["on_mp", "off_mp", "on_ortg_w", "on_drtg_w", "off_ortg_w", "off_drtg_w"]].sum()
    for c in ["ortg", "drtg"]:
        g[f"on_{c}"] = g[f"on_{c}_w"] / g["on_mp"]
        g[f"off_{c}"] = g[f"off_{c}_w"] / g["off_mp"].replace(0, np.nan)
    shrink = g["on_mp"] / (g["on_mp"] + ONOFF_SHRINK_MIN)
    g["on_net_raw"] = g["on_ortg"] - g["on_drtg"]
    g["onoff_off_raw"] = g["on_ortg"] - g["off_ortg"]
    g["onoff_def_raw"] = g["off_drtg"] - g["on_drtg"]
    for c in ["on_net", "onoff_off", "onoff_def"]:
        g[c] = g[f"{c}_raw"] * shrink
    keep = ["on_ortg", "on_drtg", "off_ortg", "off_drtg", "on_net_raw", "onoff_off_raw", "onoff_def_raw",
            "on_net", "onoff_off", "onoff_def"]
    return a.join(g[keep], how="left")


def weighted_z(x, w):
    m = np.average(x, weights=w)
    sd = np.sqrt(np.average((x - m) ** 2, weights=w))
    return (x - m) / sd


def value_players(df):
    w = df["MP"]
    bpm_mean = np.average(df["bpm"], weights=w)
    bpm_sd = np.sqrt(np.average((df["bpm"] - bpm_mean) ** 2, weights=w))

    z = pd.DataFrame(index=df.index)
    for k in WEIGHTS:
        col = df[k]
        z[k] = weighted_z(col.fillna(col.median()), w)
    df["composite_z"] = sum(z[k] * wt for k, wt in WEIGHTS.items()) / sum(WEIGHTS.values())
    df["proj_mp"] = df["MP"] / df["G"] * PROJ_GAMES

    def vorp_from_z(zs):
        rating = bpm_mean + zs * bpm_sd
        return (rating - REPLACEMENT_BPM) * df["proj_mp"] / SEASON_MINUTES

    df["impact_rating"] = bpm_mean + df["composite_z"] * bpm_sd
    df["proj_vorp"] = vorp_from_z(df["composite_z"])

    replacement = df["salary"].quantile(0.05)
    wins = df["proj_vorp"].clip(lower=0)
    dpv = (df["salary"].sum() - replacement * len(df)) / wins.sum()
    df["value"] = replacement + wins * dpv
    df["surplus"] = df["value"] - df["salary"]

    sign = np.sign(df["surplus"])
    agree = 0
    for k in WEIGHTS:
        v_k = replacement + vorp_from_z(z[k]).clip(lower=0) * dpv
        df[f"value_{k}"] = v_k
        agree = agree + (np.sign(v_k - df["salary"]) == sign).astype(int)
    df["metrics_agree"] = agree

    big = df["surplus"].abs() >= np.maximum(VERDICT_MIN, 0.15 * df["salary"])
    df["verdict"] = np.where(big & (df["surplus"] > 0), "UNDERVALUED",
                             np.where(big & (df["surplus"] < 0), "OVERVALUED", "FAIR"))
    df["confidence"] = np.where(df["verdict"] == "FAIR", "",
                                np.select([df["metrics_agree"] >= 5, df["metrics_agree"] >= 4],
                                          ["high", "medium"], "low"))
    return df.sort_values("surplus", ascending=False).reset_index(drop=True), replacement, dpv


def build(season, refresh=False):
    sal = load_salaries(season, refresh)
    adv_frames, onoff_frames = [], []
    for s in (season, season - 1):
        try:
            a, o = season_data(s, refresh)
            adv_frames.append(a)
            onoff_frames.append(o)
        except Exception as e:
            print(f"Could not load {s} season: {e}")
    stats = combine(adv_frames, onoff_frames)
    df = sal.merge(stats.reset_index(), on="Player", how="inner")
    df = df[(df["G"] >= MIN_GAMES) & (df["salary"] >= MIN_SALARY_FLOOR)].copy()
    return value_players(df)


def money(x, sign=False):
    s = "-" if x < 0 else ("+" if sign and x > 0 else "")
    return f"{s}${abs(x) / 1e6:,.1f}M"


def table(df):
    out = pd.DataFrame({
        "Player": df["Player"], "Team": df["team"], "Age": df["Age"].astype("Int64"),
        "Impact": df["impact_rating"].round(1), "Salary": df["salary"].map(money),
        "Value": df["value"].map(money), "Surplus": df["surplus"].map(lambda x: money(x, True)),
        "Verdict": df["verdict"], "Agree": df["metrics_agree"].astype(str) + "/5",
    })
    return out.to_string(index=False)


def report(df, replacement, dpv, season):
    label = f"{season - 1}-{str(season)[2:]}"
    print(f"\n{label} NBA Contract Value Model  ({len(df)} players)\n")
    print("Impact rating blends: " + ", ".join(f"{LABELS[k]} {w:.0%}" for k, w in WEIGHTS.items()))
    print(f"Replacement-level salary   {money(replacement)}")
    print(f"Market price of 1 VORP     {money(dpv)}\n")
    counts = df["verdict"].value_counts()
    print(f"Undervalued {counts.get('UNDERVALUED', 0)}  |  Fair {counts.get('FAIR', 0)}  |  Overvalued {counts.get('OVERVALUED', 0)}\n")
    print("Most underpaid")
    print(table(df.head(15)), "\n")
    print("Most overpaid")
    print(table(df.tail(15).iloc[::-1]), "\n")
    teams = df.groupby("team")["surplus"].sum().sort_values(ascending=False)
    print("Team cap efficiency (total surplus value)")
    print(teams.map(lambda x: money(x, True)).to_string(), "\n")
    return teams


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).lower()


def player_card(df, dpv, name):
    hit = df[df["Player"].map(plain).str.contains(plain(name), regex=False)]
    if hit.empty:
        print(f"No qualified player matching '{name}'")
        return
    for _, r in hit.iterrows():
        print(f"\n{r['Player']} ({r['team']}, age {int(r['Age'])})")
        print(f"  Verdict          {r['verdict']}" + (f" ({r['confidence']} confidence, {r['metrics_agree']}/5 metrics agree)" if r["verdict"] != "FAIR" else ""))
        print(f"  Salary           {money(r['salary'])}")
        print(f"  Estimated value  {money(r['value'])}")
        print(f"  Surplus          {money(r['surplus'], True)}\n")
        print(f"  Box Plus/Minus           {r['bpm']:+.1f}")
        print(f"  Win Shares/48            {r['ws48']:.3f}")
        if pd.notna(r["on_ortg"]):
            print(f"  On-court ORtg / DRtg     {r['on_ortg']:.1f} / {r['on_drtg']:.1f}   (net {r['on_net_raw']:+.1f})")
            print(f"  Off-court ORtg / DRtg    {r['off_ortg']:.1f} / {r['off_drtg']:.1f}")
            print(f"  On/off offense           {r['onoff_off_raw']:+.1f}")
            print(f"  On/off defense           {r['onoff_def_raw']:+.1f}   (positive = opponents score less with him on)")
        print(f"  Projected VORP           {r['proj_vorp']:.1f}\n")
        print("  Value by metric")
        for k in WEIGHTS:
            print(f"    {LABELS[k]:<26}{money(r[f'value_{k}'])}")


def plot(df, teams, season, dpv):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 7.5), gridspec_kw={"width_ratios": [1.3, 1]})
    colors = df["verdict"].map({"UNDERVALUED": "#2a6fdb", "OVERVALUED": "#d1495b", "FAIR": "#b8bcc4"})
    a1.scatter(df["salary"] / 1e6, df["value"] / 1e6, s=20, c=colors, alpha=0.7, edgecolor="none")
    lim = max(df["salary"].max(), df["value"].max()) / 1e6 * 1.05
    a1.plot([0, lim], [0, lim], color="#6b7280", ls="--", lw=1)
    for _, r in pd.concat([df.head(5), df.tail(5)]).iterrows():
        a1.annotate(r["Player"], (r["salary"] / 1e6, r["value"] / 1e6), fontsize=8.5, xytext=(4, 4), textcoords="offset points")
    for lbl, c in [("Undervalued", "#2a6fdb"), ("Fair", "#b8bcc4"), ("Overvalued", "#d1495b")]:
        a1.scatter([], [], color=c, label=lbl, s=30)
    a1.legend(frameon=False, loc="upper left")
    a1.set_xlim(0, lim); a1.set_ylim(0, lim)
    a1.set_xlabel("Actual salary ($M)")
    a1.set_ylabel("Estimated value ($M)")
    a1.set_title("Salary vs. on-court value  (above line = underpaid)", loc="left", fontweight="bold")

    bar_colors = ["#2a6fdb" if x > 0 else "#d1495b" for x in teams.values]
    a2.barh(teams.index[::-1], teams.values[::-1] / 1e6, color=bar_colors[::-1], height=0.7)
    a2.axvline(0, color="#6b7280", lw=1)
    a2.set_xlabel("Total surplus value ($M)")
    a2.set_title("Team cap efficiency", loc="left", fontweight="bold")
    a2.tick_params(axis="y", labelsize=9)
    for ax in (a1, a2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"NBA Contract Value Model, {season - 1}-{str(season)[2:]}   |   1 VORP ≈ {money(dpv)}",
                 x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig("contract_value.png", dpi=150, facecolor="white")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--refresh"]
    season = season_end_year()
    df, rep, dpv = build(season, refresh="--refresh" in sys.argv)
    if args:
        for name in args:
            player_card(df, dpv, name)
    else:
        teams = report(df, rep, dpv, season)
        plot(df, teams, season, dpv)
        df.to_csv(f"player_values_{season}.csv", index=False)
        print(f"Saved contract_value.png and player_values_{season}.csv")
