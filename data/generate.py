"""
Fluenta - synthetic marketing funnel dataset generator
------------------------------------------------------
Fictional language-learning subscription app (7-day free trial).
Period: 2026-01-01 .. 2026-06-30. All data is SYNTHETIC.

Usage:  python generate.py [output_dir] [--validate]
Needs:  numpy, pandas
"""
import os
import sys
import math
import numpy as np
import pandas as pd

OUT = next((a for a in sys.argv[1:] if not a.startswith("--")), "data")
VALIDATE = "--validate" in sys.argv
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2026)

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
START = pd.Timestamp("2026-01-01")
END = pd.Timestamp("2026-06-30")
CUTOFF = pd.Timestamp("2026-06-30 23:59:59")
DAYS = pd.date_range(START, END, freq="D")
EXP_START = pd.Timestamp("2026-05-04")
EXP_END = pd.Timestamp("2026-06-14 23:59:59")
BUG_START = pd.Timestamp("2026-03-10")
BUG_END = pd.Timestamp("2026-04-25 23:59:59")
TT_START = pd.Timestamp("2026-02-01")
FX = {1: 0.92, 2: 0.92, 3: 0.93, 4: 0.93, 5: 0.92, 6: 0.91}  # EUR per 1 USD

COUNTRIES = ["DE", "GB", "FR", "ES", "IT", "NL", "PL"]
COUNTRY_P = np.array([.40, .16, .14, .11, .07, .07, .05])
CTRY_SIGNUP = {"DE": 1.0, "GB": 1.12, "FR": 1.0, "ES": .95, "IT": .95, "NL": 1.05, "PL": .85}
DEV_SIGNUP = {"ios": 1.10, "android": .95, "web": .88}
DEV_ONB = {"ios": 1.04, "android": 1.0, "web": .88}
WEEK = [1.0, 1.0, .98, .97, .92, .90, 1.12]  # Mon..Sun
HOUR_W = np.array([1, .6, .4, .3, .3, .5, 1, 1.8, 2.2, 2.4, 2.4, 2.5, 2.6, 2.5,
                   2.4, 2.5, 2.7, 3.0, 3.6, 4.2, 4.4, 3.8, 2.6, 1.6])
HOUR_P = HOUR_W / HOUR_W.sum()

# channel -> funnel parameters.  cpc = cost per landing session (paid only)
CH = {
    "google_brand":    dict(paid=True,  base=220, cpc=.30, ctr=.09,  signup=.22, onb=.74, trial=.40, t2p=.55, ann=.34, refund=.04, ret=.80, dev=[.30, .30, .40]),
    "google_nonbrand": dict(paid=True,  base=320, cpc=.60, ctr=.045, signup=.15, onb=.72, trial=.36, t2p=.52, ann=.34, refund=.04, ret=.78, dev=[.30, .30, .40]),
    "meta":            dict(paid=True,  base=380, cpc=.45, ctr=.011, signup=.13, onb=.70, trial=.33, t2p=.42, ann=.30, refund=.05, ret=.74, dev=[.42, .40, .18]),
    "tiktok":          dict(paid=True,  base=0,   cpc=.22, ctr=.009, signup=.105, onb=.66, trial=.30, t2p=.20, ann=.22, refund=.09, ret=.60, dev=[.48, .50, .02]),
    "youtube":         dict(paid=True,  base=90,  cpc=.27, ctr=.0045, signup=.07, onb=.68, trial=.30, t2p=.44, ann=.33, refund=.04, ret=.77, dev=[.35, .35, .30]),
    "influencer":      dict(paid=True,  base=110, cpc=.38, ctr=.012, signup=.11, onb=.72, trial=.34, t2p=.40, ann=.38, refund=.05, ret=.70, dev=[.45, .40, .15]),
    "organic":         dict(paid=False, base=350, cpc=0,   ctr=0,    signup=.10, onb=.72, trial=.36, t2p=.55, ann=.36, refund=.03, ret=.80, dev=[.28, .30, .42]),
    "email":           dict(paid=False, base=90,  cpc=0,   ctr=0,    signup=.20, onb=.78, trial=.42, t2p=.58, ann=.45, refund=.02, ret=.84, dev=[.40, .35, .25]),
    "direct":          dict(paid=False, base=240, cpc=0,   ctr=0,    signup=.14, onb=.75, trial=.40, t2p=.58, ann=.40, refund=.03, ret=.82, dev=[.40, .35, .25]),
}

# campaigns: id, name, channel, start, end, weight, cpc_mult, signup_mult
def _c(i, n, ch, s, e, w, cm=1.0, sm=1.0, obj="conversion"):
    return dict(id=i, name=n, channel=ch, start=pd.Timestamp(s), end=pd.Timestamp(e),
                weight=w, cpc_mult=cm, signup_mult=sm, objective=obj)

CAMPS = [
    _c("C101", "G_Brand_AlwaysOn", "google_brand", "2026-01-01", "2026-06-30", 1.0),
    _c("C102", "G_NonBrand_DE_Core", "google_nonbrand", "2026-01-01", "2026-06-30", .60),
    _c("C103", "G_NonBrand_FR_ES", "google_nonbrand", "2026-01-01", "2026-06-30", .30, 1.2),
    _c("C104", "G_PMax_Test", "google_nonbrand", "2026-03-01", "2026-05-15", .10, .9, .8),
    _c("C201", "META_Resolution_Jan", "meta", "2026-01-01", "2026-02-15", .50, 1.0, 1.05, "awareness"),
    _c("C202", "META_LAL_AllMarkets", "meta", "2026-01-01", "2026-06-30", .35),
    _c("C203", "META_Retarget_Visitors", "meta", "2026-01-15", "2026-06-30", .15, .8, 1.4, "retargeting"),
    _c("C301", "TT_Creator_Challenge", "tiktok", "2026-02-01", "2026-04-30", .50, 1.0, 1.0, "awareness"),
    _c("C302", "TT_SparkAds_Spring", "tiktok", "2026-03-01", "2026-06-30", .35),
    _c("C303", "TT_Vibes_v2", "tiktok", "2026-04-15", "2026-06-30", .35, .9),
    _c("C401", "YT_Preroll_Learning", "youtube", "2026-01-01", "2026-06-30", .60, 1.0, 1.0, "awareness"),
    _c("C402", "YT_Shorts_Test", "youtube", "2026-03-15", "2026-06-30", .40, .8, .9),
    _c("C501", "INF_Polyglot_Codes", "influencer", "2026-01-01", "2026-06-30", .65),
    _c("C502", "AFF_StudyBlogs", "influencer", "2026-02-01", "2026-06-30", .35),
    _c("E001", "CRM_Weekly_Newsletter", "email", "2026-01-01", "2026-06-30", .70, 1.0, 1.0, "retention"),
    _c("E002", "CRM_Winback", "email", "2026-01-01", "2026-06-30", .30, 1.0, 1.0, "retention"),
]
CAMP_BY_CH = {}
for c in CAMPS:
    CAMP_BY_CH.setdefault(c["channel"], []).append(c)

SPIKES = set(rng.choice(np.arange(10, 180), 9, replace=False).tolist())


def meta_fatigue(day):
    d = (day - pd.Timestamp("2026-03-25")).days
    if d <= 0:
        return 1.0
    return max(.82, 1 - .18 * min(d, 66) / 66)


def lam_for(ch, d, day, w, season):
    c = CH[ch]
    if ch == "google_brand":
        return c["base"] * (1 + .4 * d / 180) * w * season
    if ch == "organic":
        return c["base"] * (1 + .25 * d / 180) * w * season
    if ch == "email":
        return c["base"] * (1.9 if day.dayofweek in (1, 3) else .45)
    if ch == "influencer":
        m = 3.0 if d in SPIKES else (1.6 if (d - 1) in SPIKES else 1.0)
        return c["base"] * m * w
    return c["base"] * w * season


# --------------------------------------------------------------------------
# 1. Sessions + ad spend (day x channel)
# --------------------------------------------------------------------------
sess_parts, spend_rows = [], []
for d, day in enumerate(DAYS):
    w = WEEK[day.dayofweek]
    season = 1 + .45 * math.exp(-d / 9)
    for ch, c in CH.items():
        ramp = 0.0
        if ch == "tiktok":
            if day < TT_START:
                continue
            ramp = min(1, (day - TT_START).days / 73)
            lam = (150 + 500 * ramp) * w
        else:
            lam = lam_for(ch, d, day, w, season)
        n = rng.poisson(lam * rng.lognormal(0, .08))
        if n == 0:
            continue

        sig_m, cpc_m = 1.0, 1.0
        if ch == "meta":
            f = meta_fatigue(day)
            sig_m, cpc_m = f, 1 + (1 - f) * 1.1
        if ch == "tiktok":
            cpc_m = 1 + .35 * ramp

        hours = rng.choice(24, n, p=HOUR_P)
        ts = day + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(rng.integers(0, 3600, n), unit="s")
        dev = rng.choice(["ios", "android", "web"], n, p=c["dev"])
        ctry = rng.choice(COUNTRIES, n, p=COUNTRY_P)

        act = [x for x in CAMP_BY_CH.get(ch, []) if x["start"] <= day <= x["end"]]
        if act:
            wt = np.array([x["weight"] for x in act], float)
            idx = rng.choice(len(act), n, p=wt / wt.sum())
            camp = np.array([act[i]["id"] for i in idx], dtype=object)
            camp_sm = np.array([act[i]["signup_mult"] for i in idx])
        else:
            camp = np.array([None] * n, dtype=object)
            camp_sm = np.ones(n)

        p = (c["signup"] * pd.Series(dev).map(DEV_SIGNUP).values
             * pd.Series(ctry).map(CTRY_SIGNUP).values * sig_m * camp_sm)
        signed = rng.random(n) < np.clip(p, 0, .95)

        sess_parts.append(pd.DataFrame({
            "session_ts": ts, "channel": ch, "campaign": camp, "device": dev,
            "country": ctry, "signed": signed}))

        if c["paid"]:
            for x in act:
                k = int((camp == x["id"]).sum())
                if k == 0:
                    continue
                spend = k * c["cpc"] * cpc_m * x["cpc_mult"] * rng.lognormal(0, .06)
                clicks = int(round(k * rng.uniform(1.06, 1.22)))
                impr = int(round(clicks / c["ctr"] * rng.uniform(.9, 1.1)))
                spend_rows.append(dict(date=day, campaign_id=x["id"], channel=ch,
                                       impressions=impr, clicks=clicks, spend_eur=spend))

S = pd.concat(sess_parts, ignore_index=True).sort_values("session_ts").reset_index(drop=True)
S["session_id"] = ["S" + str(i).zfill(7) for i in range(1, len(S) + 1)]
S["visitor_id"] = ["V" + str(v).zfill(7) for v in rng.integers(1, int(len(S) * .9), len(S))]
S["landing_page"] = rng.choice(["home", "pricing", "blog", "app_store_page", "campaign_lp"], len(S),
                               p=[.30, .12, .18, .22, .18])

# --------------------------------------------------------------------------
# 2. Users + funnel stages
# --------------------------------------------------------------------------
U = S[S.signed].copy()
U["signup_ts"] = U.session_ts + pd.to_timedelta(rng.integers(20, 720, len(U)), unit="s")
U = U.sort_values("signup_ts").reset_index()
U = U.rename(columns={"index": "session_idx"})
U["user_id"] = ["U" + str(i).zfill(6) for i in range(1, len(U) + 1)]
S["user_id"] = None
S.loc[U.session_idx.values, "user_id"] = U.user_id.values
n = len(U)

U["signup_method"] = rng.choice(["email", "google", "apple", "facebook"], n, p=[.50, .25, .20, .05])

# onboarding (Android bug 10 Mar - 25 Apr)
bug = (U.device == "android") & (U.signup_ts >= BUG_START) & (U.signup_ts <= BUG_END)
onb_p = (U.channel.map({k: v["onb"] for k, v in CH.items()}).values
         * U.device.map(DEV_ONB).values * np.where(bug, .66, 1.0))
U["onboarded"] = rng.random(n) < np.clip(onb_p, 0, .95)
U["onboarding_completed_ts"] = pd.NaT
U.loc[U.onboarded, "onboarding_completed_ts"] = (
    U.signup_ts + pd.to_timedelta(rng.integers(120, 1800, n), unit="s"))[U.onboarded]

# paywall view (95% of onboarded)
U["viewed"] = U.onboarded & (rng.random(n) < .95)
U["paywall_viewed_ts"] = pd.NaT
U.loc[U.viewed, "paywall_viewed_ts"] = (
    U.onboarding_completed_ts + pd.to_timedelta(rng.integers(5, 120, n), unit="s"))[U.viewed]

# experiment assignment (+ Android logging bug => SRM, + contamination)
inwin = U.viewed & (U.paywall_viewed_ts >= EXP_START) & (U.paywall_viewed_ts <= EXP_END)
var = np.where(rng.random(n) < .5, "treatment", "control")
bugvar = (U.device == "android").values & (var == "treatment") & (rng.random(n) < .10)
var = np.where(bugvar, "control", var)
U["variant"] = np.where(inwin, var, None)

# trial start
trial_p = (U.channel.map({k: v["trial"] for k, v in CH.items()}).values
           * np.where(U.device == "web", .95, 1.0) + np.where(U.variant == "treatment", .035, 0))
U["trial_started"] = U.viewed & (rng.random(n) < np.clip(trial_p, 0, .95))
U["trial_start_ts"] = pd.NaT
U.loc[U.trial_started, "trial_start_ts"] = (
    U.paywall_viewed_ts + pd.to_timedelta(rng.integers(30, 7200, n), unit="s"))[U.trial_started]

# trial outcome (right-censored at CUTOFF)
resolved = U.trial_started & ((U.trial_start_ts + pd.Timedelta(days=7)) <= CUTOFF)
t2p_p = (U.channel.map({k: v["t2p"] for k, v in CH.items()}).values
         * np.where(U.variant == "treatment", .905, 1.0))
U["paid"] = resolved & (rng.random(n) < np.clip(t2p_p, 0, .95))
U["paid_ts"] = pd.NaT
U.loc[U.paid, "paid_ts"] = (
    U.trial_start_ts + pd.Timedelta(days=7) + pd.to_timedelta(rng.integers(0, 300, n), unit="m"))[U.paid]
canc = resolved & ~U.paid
U["trial_cancelled_ts"] = pd.NaT
U.loc[canc, "trial_cancelled_ts"] = (
    U.trial_start_ts + pd.to_timedelta(rng.integers(3600, 6 * 86400, n), unit="s"))[canc]

# --------------------------------------------------------------------------
# 3. Payments
# --------------------------------------------------------------------------
pay = []
pid = 0
for r in U[U.paid].itertuples():
    c = CH[r.channel]
    annual = rng.random() < c["ann"]
    if annual:
        plan, amt = "annual", (47.99 if r.channel == "influencer" else 59.99)
    else:
        plan, amt = "monthly", (7.99 if r.channel == "influencer" and rng.random() < .5 else 9.99)
    refunded = rng.random() < c["refund"]
    pid += 1
    pay.append(dict(payment_id="P" + str(pid).zfill(6), user_id=r.user_id, payment_ts=r.paid_ts,
                    plan=plan, amount_eur=amt, status="refunded" if refunded else "success"))
    if (not annual) and (not refunded) and rng.random() < c["ret"]:
        t2 = r.paid_ts + pd.Timedelta(days=30)
        if t2 <= CUTOFF:
            pid += 1
            pay.append(dict(payment_id="P" + str(pid).zfill(6), user_id=r.user_id, payment_ts=t2,
                            plan=plan, amount_eur=amt, status="success"))
P = pd.DataFrame(pay)

# --------------------------------------------------------------------------
# 4. Experiment assignment table (+ contamination)
# --------------------------------------------------------------------------
E = U[inwin][["user_id", "variant", "paywall_viewed_ts"]].rename(
    columns={"paywall_viewed_ts": "assigned_ts"}).copy()
E["experiment_name"] = "paywall_social_proof_v1"
dup = E.sample(frac=.015, random_state=7).copy()
dup["variant"] = np.where(dup.variant == "control", "treatment", "control")
dup["assigned_ts"] = dup.assigned_ts + pd.to_timedelta(rng.integers(1, 4, len(dup)), unit="D")
E = pd.concat([E, dup]).sort_values("assigned_ts").reset_index(drop=True)

# --------------------------------------------------------------------------
# 5. Internal test accounts (should be excluded by the analyst)
# --------------------------------------------------------------------------
tu, ts_rows, tp_rows, te_rows = [], [], [], []
for i in range(1, 46):
    t0 = START + pd.Timedelta(seconds=int(rng.integers(0, int((END - START).total_seconds() - 8 * 86400))))
    uid = f"TEST_{i:04d}"
    su = t0 + pd.Timedelta(minutes=2)
    ob = su + pd.Timedelta(minutes=5)
    pw = ob + pd.Timedelta(minutes=1)
    tr = pw + pd.Timedelta(minutes=1)
    pdts = tr + pd.Timedelta(days=7)
    tu.append(dict(user_id=uid, signup_ts=su, signup_method="email", device="web", country="DE",
                   onboarding_completed_ts=ob, paywall_viewed_ts=pw, trial_start_ts=tr,
                   paid_ts=pdts if pdts <= CUTOFF else pd.NaT, trial_cancelled_ts=pd.NaT))
    ts_rows.append(dict(session_ts=t0, channel="direct", campaign=None, device="web", country="DE",
                        user_id=uid))
    if pdts <= CUTOFF:
        tp_rows.append(dict(user_id=uid, payment_ts=pdts, plan="monthly", amount_eur=9.99, status="success"))
    if EXP_START <= pw <= EXP_END:
        te_rows.append(dict(user_id=uid, variant=str(rng.choice(["control", "treatment"])),
                            assigned_ts=pw, experiment_name="paywall_social_proof_v1"))

# --------------------------------------------------------------------------
# 6. Validation on CLEAN data (before messing it up)
# --------------------------------------------------------------------------
if VALIDATE:
    Sp = pd.DataFrame(spend_rows)
    Sp["month"] = Sp.date.dt.month
    U["month"] = U.signup_ts.dt.month
    print("\n=== Per channel (clean) ===")
    g = U.groupby("channel").agg(signups=("user_id", "count"), onb=("onboarded", "mean"),
                                 trials=("trial_started", "sum"), paid=("paid", "sum"))
    sess = S.groupby("channel").size().rename("sessions")
    sp = Sp.groupby("channel").spend_eur.sum().rename("spend")
    t = g.join(sess).join(sp).fillna(0)
    t["cost_per_signup"] = t.spend / t.signups
    t["CAC"] = t.spend / t.paid
    t["sess_to_signup"] = t.signups / t.sessions
    print(t.round(3).to_string())
    print("\n=== Monthly blended CAC and paid-channel CAC ===")
    paid_ch = [k for k, v in CH.items() if v["paid"]]
    m = pd.DataFrame({
        "spend": Sp.groupby("month").spend_eur.sum(),
        "paid_all": U.groupby("month").paid.sum(),
        "paid_from_paid_ch": U[U.channel.isin(paid_ch)].groupby("month").paid.sum(),
        "signups": U.groupby("month").size()})
    m["blended_CAC"] = m.spend / m.paid_all
    m["paid_ch_CAC"] = m.spend / m.paid_from_paid_ch
    print(m.round(2).to_string())
    print("\n=== Android onboarding rate by period ===")
    U["period"] = np.where(U.signup_ts < BUG_START, "pre", np.where(U.signup_ts <= BUG_END, "bug", "post"))
    print(U.pivot_table(index="device", columns="period", values="onboarded", aggfunc="mean").round(3).to_string())
    print("\n=== Experiment (clean, first assignment only) ===")
    X = U[inwin]
    print(X.groupby("variant").agg(users=("user_id", "count"), trials=("trial_started", "sum"),
                                   resolved_paid=("paid", "sum")))
    cn, tn = (X.variant == "control").sum(), (X.variant == "treatment").sum()
    tot = cn + tn
    chi = ((cn - tot / 2) ** 2 + (tn - tot / 2) ** 2) / (tot / 2)
    print(f"SRM chi2={chi:.2f}  p={math.erfc(math.sqrt(chi / 2)):.2e}  control share={cn / tot:.3f}")
    for v in ["control", "treatment"]:
        xv = X[X.variant == v]
        tr_rate = xv.trial_started.mean()
        t2p = xv[xv.trial_started].paid.mean()
        print(f"{v:9s} paywall->trial={tr_rate:.4f}  trial->paid={t2p:.4f}  paid/paywall={xv.paid.mean():.4f}")
    print("\nTotals: sessions", len(S), "users", len(U), "paid users", int(U.paid.sum()),
          "payments", len(P), "total spend EUR", round(Sp.spend_eur.sum()))

# --------------------------------------------------------------------------
# 7. Make it messy and write files
# --------------------------------------------------------------------------
def choose(arr, options, probs):
    return rng.choice(options, len(arr), p=np.array(probs) / np.sum(probs))

SRC = {
    "google_brand": (["google", "Google", "google_ads", "GOOGLE", "Google Ads", "adwords"], [.55, .15, .12, .08, .07, .03]),
    "google_nonbrand": (["google", "Google", "google_ads", "GOOGLE", "Google Ads", "adwords"], [.55, .15, .12, .08, .07, .03]),
    "meta": (["facebook", "Facebook", "fb", "FB Ads", "meta", "instagram", "IG", "Instagram"], [.30, .12, .10, .08, .12, .14, .06, .08]),
    "tiktok": (["tiktok", "TikTok", "tik_tok", "tiktok_ads", "TT"], [.55, .2, .1, .1, .05]),
    "youtube": (["youtube", "YouTube", "yt", "Youtube_Ads"], [.5, .25, .15, .1]),
    "influencer": (["influencer", "Influencer", "creator", "affiliate"], [.4, .2, .2, .2]),
    "organic": (["google", "bing", "duckduckgo", "ecosia"], [.72, .12, .07, .09]),
    "email": (["newsletter", "email", "Email", "crm", "Newsletter"], [.4, .25, .15, .1, .1]),
    "direct": (["(direct)", "direct", "(none)", None], [.6, .2, .1, .1]),
}
MED = {
    "google_brand": (["cpc", "CPC", "ppc", "paid_search"], [.7, .15, .1, .05]),
    "google_nonbrand": (["cpc", "CPC", "ppc", "paid_search"], [.7, .15, .1, .05]),
    "meta": (["paid_social", "paid-social", "Paid Social", "social_paid"], [.6, .15, .15, .1]),
    "tiktok": (["paid_social", "paid-social", "Paid Social", "social_paid"], [.6, .15, .15, .1]),
    "youtube": (["paid_video", "paid-video", "video"], [.7, .2, .1]),
    "influencer": (["influencer", "referral", "affiliate"], [.5, .3, .2]),
    "organic": (["organic", "Organic", "seo"], [.8, .1, .1]),
    "email": (["email", "Email", "e-mail"], [.8, .1, .1]),
    "direct": (["(none)", "none", None], [.7, .2, .1]),
}
SS = pd.concat([S[["session_id", "session_ts", "visitor_id", "user_id", "channel", "campaign",
                   "device", "country", "landing_page"]],
                pd.DataFrame(ts_rows)], ignore_index=True)
SS["utm_source"] = None
SS["utm_medium"] = None
for ch in CH:
    ix = SS.index[SS.channel == ch]
    SS.loc[ix, "utm_source"] = choose(ix, *SRC[ch])
    SS.loc[ix, "utm_medium"] = choose(ix, *MED[ch])
# campaign tags: 8% missing on tagged channels, 3% lowercase
SS["utm_campaign"] = SS.campaign
has = SS.utm_campaign.notna()
r = rng.random(len(SS))
SS.loc[has & (r < .05), "utm_campaign"] = None
SS.loc[has & (r >= .05) & (r < .08), "utm_campaign"] = "(not set)"
low = has & (r >= .08) & (r < .11)
SS.loc[low, "utm_campaign"] = SS.loc[low, "utm_campaign"].str.lower()

CTRY_VAR = {"DE": ["DE", "de", "Germany", "Deutschland"], "GB": ["GB", "UK", "gb", "United Kingdom"],
            "FR": ["FR", "fr", "France"], "ES": ["ES", "es", "Spain"], "IT": ["IT", "it", "Italy"],
            "NL": ["NL", "nl", "Netherlands"], "PL": ["PL", "pl", "Poland"]}
DEV_VAR = {"ios": ["iOS", "IOS", "ios"], "android": ["Android", "ANDROID"], "web": ["Web", "desktop"]}


def mess_country(s):
    s = s.copy()
    m = rng.random(len(s)) < .08
    s[m] = [rng.choice(CTRY_VAR[c][1:]) for c in s[m]]
    m2 = rng.random(len(s)) < .01
    s[m2] = None
    return s


def mess_device(s):
    s = s.copy()
    m = rng.random(len(s)) < .05
    s[m] = [rng.choice(DEV_VAR[c]) for c in s[m]]
    m2 = rng.random(len(s)) < .02
    s[m2] = None
    return s


SS["country"] = mess_country(SS.country)
SS["device"] = mess_device(SS.device)
SS = SS.sort_values("session_ts")
SS["session_ts"] = SS.session_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
SS = SS[["session_id", "session_ts", "visitor_id", "user_id", "utm_source", "utm_medium",
         "utm_campaign", "device", "country", "landing_page"]]
SS = pd.concat([SS, SS.sample(frac=.015, random_state=3)]).sort_values(["session_ts", "session_id"])
SS.to_csv(f"{OUT}/sessions.csv", index=False)

UU = pd.concat([U[["user_id", "signup_ts", "signup_method", "device", "country",
                   "onboarding_completed_ts", "paywall_viewed_ts", "trial_start_ts", "paid_ts",
                   "trial_cancelled_ts"]], pd.DataFrame(tu)], ignore_index=True).sort_values("signup_ts")
UU["country"] = mess_country(UU.country)
UU["device"] = mess_device(UU.device)
m = UU.trial_start_ts.notna() & (rng.random(len(UU)) < .004)
UU.loc[m, "trial_start_ts"] = UU.loc[m, "signup_ts"] - pd.Timedelta(hours=2)
for col in ["signup_ts", "onboarding_completed_ts", "paywall_viewed_ts", "trial_start_ts",
            "paid_ts", "trial_cancelled_ts"]:
    UU[col] = UU[col].dt.strftime("%Y-%m-%d %H:%M:%S")
alt = rng.random(len(UU)) < .03
UU.loc[alt, "signup_ts"] = pd.to_datetime(UU.loc[alt, "signup_ts"]).dt.strftime("%d/%m/%Y %H:%M")
UU = pd.concat([UU, UU.sample(frac=.005, random_state=5)]).sort_values("user_id")
UU.to_csv(f"{OUT}/users.csv", index=False)

EE = pd.concat([E[["user_id", "experiment_name", "variant", "assigned_ts"]], pd.DataFrame(te_rows)],
               ignore_index=True).sort_values("assigned_ts")
EE["assigned_ts"] = EE.assigned_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
EE.to_csv(f"{OUT}/experiment_assignments.csv", index=False)

PP = pd.concat([P, pd.DataFrame(tp_rows)], ignore_index=True)
PP["payment_ts"] = pd.to_datetime(PP.payment_ts)
PP = PP.sort_values("payment_ts").reset_index(drop=True)
miss = PP.payment_id.isna()
PP.loc[miss, "payment_id"] = ["PT" + str(i).zfill(4) for i in range(miss.sum())]
PP["payment_ts"] = PP.payment_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
PP = pd.concat([PP, PP.sample(frac=.008, random_state=9)]).sort_values("payment_ts")
PP.to_csv(f"{OUT}/payments.csv", index=False)

CHAN_LABEL = {
    "google_brand": ["Google Ads", "google", "GOOGLE ADS"], "google_nonbrand": ["Google Ads", "google", "GOOGLE ADS"],
    "meta": ["Meta", "Facebook Ads", "FB", "Instagram"], "tiktok": ["TikTok", "tiktok", "TikTok Ads"],
    "youtube": ["YouTube", "YT Ads", "youtube"], "influencer": ["Influencer", "Affiliate", "influencer"],
    "email": ["Email", "CRM", "email"]}
cm = []
SPD = pd.DataFrame(spend_rows)
avg_budget = SPD.groupby("campaign_id").spend_eur.mean()
for c in CAMPS:
    cm.append(dict(campaign_id=c["id"], campaign_name=c["name"],
                   channel=rng.choice(CHAN_LABEL[c["channel"]]),
                   objective=c["objective"], start_date=c["start"].strftime("%Y-%m-%d"),
                   end_date=c["end"].strftime("%Y-%m-%d"),
                   daily_budget_eur=round(float(avg_budget.get(c["id"], 0)), -1)))
pd.DataFrame(cm).to_csv(f"{OUT}/campaigns.csv", index=False)

SPD["currency"] = "EUR"
usd = (SPD.channel == "tiktok") & (SPD.date >= "2026-02-01") & (SPD.date <= "2026-03-31")
SPD["spend"] = SPD.spend_eur.round(2)
SPD.loc[usd, "spend"] = (SPD.loc[usd, "spend_eur"] / SPD.loc[usd, "date"].dt.month.map(FX)).round(2)
SPD.loc[usd, "currency"] = "USD"
SPD.loc[rng.random(len(SPD)) < .01, "spend"] = np.nan
SPD["date"] = SPD.date.dt.strftime("%Y-%m-%d")
SPD = SPD[["date", "campaign_id", "impressions", "clicks", "spend", "currency"]]
SPD = pd.concat([SPD, SPD.sample(frac=.005, random_state=11)]).sort_values(["date", "campaign_id"])
SPD.to_csv(f"{OUT}/ad_spend_daily.csv", index=False)

pd.DataFrame({"month": ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"],
              "eur_per_usd": [FX[i] for i in range(1, 7)]}).to_csv(f"{OUT}/fx_rates.csv", index=False)

print("Wrote files to", OUT)
for f in sorted(os.listdir(OUT)):
    print(f"  {f:28s} {os.path.getsize(os.path.join(OUT, f)) / 1e6:6.1f} MB")
