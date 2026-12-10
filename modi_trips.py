"""READ-ONLY research: did NIFTY 50 fall while PM Modi was abroad?

Run on the server (it only READS market data and sends one Telegram message; it changes nothing):
  sudo -u desk bash -c 'cd /home/desk/equity-desk && curl -sL https://github.com/yagnesh2428/nifty-desk/raw/main/modi_trips.py -o /tmp/modi_trips.py && .venv/bin/python /tmp/modi_trips.py'

Method (event study):
  * trip return  = NIFTY close on the last trading day ON/BEFORE the return date
                   vs the close on the last trading day BEFORE departure
  * worst dip    = lowest NIFTY low during the trip vs that pre-departure close
  * baseline     = every other window of the same number of trading days, 2014-2026
Trip dates: Wikipedia "List of international prime ministerial trips made by Narendra Modi"
(stored copy of 7 Dec 2026), completed trips only, consecutive countries merged into one tour.
Default period: the LAST 4 YEARS (pass a number of years to change it, e.g. ... modi_trips.py 10).
"""
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402

TRIPS = """
2014-06-15 2014-06-16 Bhutan
2014-07-13 2014-07-17 Brazil
2014-08-03 2014-08-05 Nepal
2014-08-30 2014-09-03 Japan
2014-09-25 2014-10-01 United States
2014-11-11 2014-11-20 Myanmar, Australia, Fiji
2014-11-25 2014-11-27 Nepal
2015-03-10 2015-03-14 Seychelles, Mauritius, Sri Lanka
2015-03-28 2015-03-29 Singapore
2015-04-09 2015-04-17 France, Germany, Canada
2015-05-14 2015-05-19 China, Mongolia, South Korea
2015-06-06 2015-06-07 Bangladesh
2015-07-06 2015-07-14 Central Asia, Russia
2015-08-16 2015-08-17 UAE
2015-09-23 2015-09-29 Ireland, United States
2015-11-12 2015-11-16 United Kingdom, Turkey
2015-11-20 2015-11-24 Malaysia, Singapore
2015-11-28 2015-11-30 France
2015-12-23 2015-12-25 Russia, Afghanistan, Pakistan
2016-03-30 2016-04-03 Belgium, United States, Saudi Arabia
2016-05-22 2016-05-23 Iran
2016-06-04 2016-06-09 Afghanistan, Qatar, Switzerland, US, Mexico
2016-06-23 2016-06-24 Uzbekistan
2016-07-07 2016-07-11 Mozambique, South Africa, Tanzania, Kenya
2016-09-02 2016-09-05 Vietnam, China
2016-09-07 2016-09-08 Laos
2016-11-10 2016-11-12 Thailand, Japan
2017-05-11 2017-05-12 Sri Lanka
2017-05-29 2017-06-03 Germany, Spain, Russia, France
2017-06-08 2017-06-09 Kazakhstan
2017-06-24 2017-06-27 Portugal, United States, Netherlands
2017-07-04 2017-07-08 Israel, Germany
2017-09-03 2017-09-07 China, Myanmar
2017-11-12 2017-11-14 Philippines
2018-01-22 2018-01-23 Switzerland
2018-02-09 2018-02-12 Jordan, Palestine, UAE, Oman
2018-04-16 2018-04-20 Sweden, United Kingdom, Germany
2018-04-27 2018-04-28 China
2018-05-11 2018-05-12 Nepal
2018-05-21 2018-05-22 Russia
2018-05-29 2018-06-02 Indonesia, Malaysia, Singapore
2018-06-09 2018-06-10 China
2018-07-23 2018-07-28 Rwanda, Uganda, South Africa
2018-08-30 2018-08-31 Nepal
2018-10-27 2018-10-30 Japan
2018-11-13 2018-11-15 Singapore
2018-11-17 2018-11-17 Maldives
2018-11-28 2018-12-03 Argentina
2019-02-21 2019-02-22 South Korea
2019-06-08 2019-06-09 Maldives, Sri Lanka
2019-06-13 2019-06-14 Kyrgyzstan
2019-06-27 2019-06-29 Japan
2019-08-17 2019-08-18 Bhutan
2019-08-22 2019-08-26 France, UAE, Bahrain
2019-09-04 2019-09-05 Russia
2019-09-21 2019-09-28 United States
2019-10-28 2019-10-29 Saudi Arabia
2019-11-02 2019-11-04 Thailand
2019-11-13 2019-11-15 Brazil
2021-03-26 2021-03-27 Bangladesh
2021-09-22 2021-09-26 United States
2021-10-29 2021-11-02 Italy, Vatican, United Kingdom
2022-05-02 2022-05-05 Germany, Denmark, France
2022-05-16 2022-05-16 Nepal
2022-05-23 2022-05-24 Japan
2022-06-26 2022-06-28 Germany, UAE
2022-09-15 2022-09-16 Uzbekistan
2022-09-26 2022-09-27 Japan
2022-11-14 2022-11-16 Indonesia
2023-05-19 2023-05-25 Japan, Papua New Guinea, Australia
2023-06-20 2023-06-25 United States, Egypt
2023-07-13 2023-07-15 France, UAE
2023-08-22 2023-08-25 South Africa, Greece
2023-09-06 2023-09-07 Indonesia
2023-11-30 2023-12-01 UAE
2024-02-13 2024-02-15 UAE, Qatar
2024-03-22 2024-03-23 Bhutan
2024-06-13 2024-06-14 Italy
2024-07-08 2024-07-10 Russia, Austria
2024-08-21 2024-08-23 Poland, Ukraine
2024-09-03 2024-09-05 Brunei, Singapore
2024-09-21 2024-09-24 United States
2024-10-10 2024-10-11 Laos
2024-10-22 2024-10-23 Russia
2024-11-16 2024-11-22 Nigeria, Brazil, Guyana
2024-12-21 2024-12-22 Kuwait
2025-02-10 2025-02-14 France, United States
2025-03-11 2025-03-12 Mauritius
2025-04-03 2025-04-06 Thailand, Sri Lanka
2025-04-22 2025-04-22 Saudi Arabia
2025-06-15 2025-06-19 Cyprus, Canada, Croatia
2025-07-02 2025-07-09 Ghana, Trinidad, Argentina, Brazil, Namibia
2025-07-23 2025-07-26 United Kingdom, Maldives
2025-08-28 2025-09-01 Japan, China
2025-11-11 2025-11-12 Bhutan
2025-11-21 2025-11-23 South Africa
2025-12-15 2025-12-18 Jordan, Ethiopia, Oman
2026-02-07 2026-02-08 Malaysia
2026-02-25 2026-02-26 Israel
2026-05-15 2026-05-20 UAE, Netherlands, Sweden, Norway, Italy
2026-06-13 2026-06-18 France, Slovakia
2026-06-27 2026-06-29 Seychelles
"""

URL = "https://api.dhan.co/v2/charts/historical"


def parse_trips(text=TRIPS):
    rows = []
    for line in text.strip().splitlines():
        a, b, where = line.split(" ", 2)
        rows.append((pd.Timestamp(a), pd.Timestamp(b), where.strip()))
    return rows


def fetch_nifty(token_fn, client_id, start=date(2013, 12, 1), end=None):
    end = end or date.today() + timedelta(days=1)
    out, s = [], start
    while s < end:
        e = min(date(s.year + 1, 1, 1), end)
        body = {"securityId": "13", "exchangeSegment": "IDX_I", "instrument": "INDEX", "expiryCode": 0,
                "oi": False, "fromDate": s.isoformat(), "toDate": e.isoformat()}
        for attempt in range(3):
            r = requests.post(URL, json=body, timeout=60, headers={
                "access-token": token_fn(attempt > 0), "client-id": str(client_id),
                "Content-Type": "application/json", "Accept": "application/json"})
            if r.status_code == 200:
                js = r.json()
                js = js.get("data", js) or {}
                if js.get("timestamp"):
                    out.append(pd.DataFrame({
                        "date": pd.to_datetime(pd.Series(js["timestamp"], dtype="int64"), unit="s", utc=True)
                        .dt.tz_convert("Asia/Kolkata").dt.tz_localize(None).dt.normalize(),
                        "high": js["high"], "low": js["low"], "close": js["close"]}))
                break
            time.sleep(2)
        s = e
        time.sleep(0.3)
    if not out:
        raise RuntimeError("Dhan returned no NIFTY daily data")
    return pd.concat(out).drop_duplicates("date").sort_values("date").reset_index(drop=True)


def study(px, trips):
    d = px["date"].to_numpy()
    c, lo = px["close"].to_numpy(float), px["low"].to_numpy(float)
    rows = []
    for a, b, where in trips:
        i0 = np.searchsorted(d, np.datetime64(a), "left") - 1        # last close BEFORE departure
        i1 = np.searchsorted(d, np.datetime64(b), "right") - 1       # last close on/before return
        if i0 < 0 or i1 >= len(c):
            continue
        i1 = max(i1, i0 + 1)                                         # weekend trip -> next trading day
        if i1 >= len(c):
            continue
        rows.append(dict(start=a.date(), end=b.date(), where=where, days=i1 - i0,
                         ret=c[i1] / c[i0] - 1, dip=lo[i0 + 1:i1 + 1].min() / c[i0] - 1))
    t = pd.DataFrame(rows)
    # baseline: all windows with the same trading-day lengths, from the first to the last trip
    first = np.searchsorted(d, np.datetime64(trips[0][0]))
    rets, dips = [], []
    for n in t["days"]:
        r = c[first + n:] / c[first:len(c) - n] - 1
        rets.append(r.mean())
        dips.append(np.mean([lo[k + 1:k + n + 1].min() / c[k] - 1 for k in range(first, len(c) - n)]))
    t["base_ret"], t["base_dip"] = rets, dips
    return t


def summary(t, px):
    base_all = []
    d, c = px["date"].to_numpy(), px["close"].to_numpy(float)
    for n in sorted(set(t["days"])):
        r = c[n:] / c[:-n] - 1
        base_all.append((n, (r < 0).mean(), (r <= -0.04).mean()))
    w = t["days"].map({n: (neg, big) for n, neg, big in base_all})
    exp_neg = np.mean([x[0] for x in w])
    exp_big = np.mean([x[1] for x in w])
    worst = t.nsmallest(5, "ret")
    lines = [
        f"🔎 NIFTY 50 during PM Modi's foreign trips ({len(t)} trips, "
        f"{t['start'].min():%b %Y}–{t['end'].max():%b %Y})",
        f"Average NIFTY move during a trip: {t['ret'].mean():+.2%} "
        f"(any similar-length period: {t['base_ret'].mean():+.2%})",
        f"Median trip move: {t['ret'].median():+.2%}",
        f"Trips where NIFTY fell: {(t['ret'] < 0).sum()}/{len(t)} = {(t['ret'] < 0).mean():.0%} "
        f"(normally {exp_neg:.0%} of similar periods fall)",
        f"Trips with a fall of 4%+ : {(t['ret'] <= -0.04).sum()} "
        f"(normal rate would give about {exp_big * len(t):.1f})",
        f"Trips with a fall of 10%+: {(t['ret'] <= -0.10).sum()}",
        f"Average worst dip during a trip: {t['dip'].mean():+.2%} (normal: {t['base_dip'].mean():+.2%})",
        "",
        "5 worst trips:",
    ] + [f"• {r.start:%d %b %Y} {r.where[:28]}: {r.ret:+.1%} (worst dip {r.dip:+.1%})" for r in worst.itertuples()]
    best = t.nlargest(3, "ret")
    lines += ["3 best trips:"] + [f"• {r.start:%d %b %Y} {r.where[:28]}: {r.ret:+.1%}" for r in best.itertuples()]
    lines += ["", "Read-only research. Trip dates: Wikipedia list (stored copy 7 Dec 2026)."]
    return "\n".join(lines)


def main():
    from equity.auth import TokenManager
    from equity.settings import get_settings
    from equity.telegram import Telegram
    s = get_settings()
    tm = TokenManager(s)
    state = {"t": None}

    def token(force=False):
        if force or state["t"] is None:
            state["t"] = (None if force else tm.saved_token()) or tm.refresh(state["t"] if force else None)
        return state["t"]

    years = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0          # default: last 4 years
    since = pd.Timestamp(date.today()) - pd.DateOffset(days=int(years * 365.25))
    px = fetch_nifty(token, s.dhan_client_id, start=(since - pd.Timedelta(days=30)).date())
    print(f"NIFTY daily rows: {len(px)} ({px['date'].min():%Y-%m-%d} to {px['date'].max():%Y-%m-%d})")
    trips = [tr for tr in parse_trips() if tr[0] >= since]
    print(f"Period: since {since:%d %b %Y} ({years:g} years) - {len(trips)} trips")
    t = study(px, trips)
    out = s.data_dir / "research"
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "modi_trips_nifty.csv", index=False)
    msg = summary(t, px)
    print(msg)
    Telegram(s.telegram_bot_token, s.telegram_chat_id, prefix="[EQ] ", background=False).send(msg)


if __name__ == "__main__":
    main()
