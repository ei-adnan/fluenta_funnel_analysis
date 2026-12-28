# Fluenta: funnel, channel and A/B test analysis

Fluenta is a fictional language-learning app with a 7-day free trial, then €9.99/month or €59.99/year. In this project I take six months of its messy marketing and product data (Jan–Jun 2026, 7 European markets) and answer three questions for the Head of Growth:

1. **Where in the funnel do we lose users?**
2. **Which marketing channels bring paying customers cost-efficiently?**
3. **Should we launch a new paywall with customer reviews?** (A/B test)

**Live case study (A/B test + dashboard):** https://ei-adnan.github.io/fluenta_funnel_analysis/ab-test-page/
**Dashboard:** [`fluenta_dashboard.pdf`](data/powerbi/fluenta_dashboard.pdf) · [`fluenta_dashboard.pbix`](data/powerbi/fluenta_dashboard.pbix)

![Power BI channel performance page](ab-test-page/dashboard_channel.png)

---

## Key findings

| Question | Finding |
|---|---|
| Funnel | The paywall is the biggest leak: only **35.6%** of users who see it start a trial. About 1 in 3 signups never finish onboarding. |
| Channels | **TikTok has the cheapest clicks (€0.25) but the most expensive customers:** CAC **€80.55** vs **€21.57** for Google. Only 19% of TikTok trials convert to paid. |
| Channel value | With an estimated LTV of about €43, **Google earns back 2.0× its CAC**, while Meta, Influencer and YouTube are break-even (about 1.1×) and **TikTok loses about €40 per customer** (0.5×). |
| A/B test | The review paywall raised trial starts **+3.4 pts** (35.2% → 38.6%, p = 0.006), but trial → paid fell **−8.1 pts** (49.8% → 41.7%, p = 0.0002). End to end, paying customers per paywall viewer went from 17.5% to 16.1%. |
| Data quality | The test failed the sample-ratio check (52.3% control, p < 0.001). The cause was Android, where treatment was missing about 380 users, so the analysis uses iOS + web only. |

## Recommendations

1. **Stop paid TikTok and move half its budget (≈ €2,700/month) to Google:** an estimated **+€4,100/month** in net value. Test organic TikTok content instead.
2. **Don't launch the review paywall.** Expected impact is about **−€3,700/month** (worst case −€8,800, best case +€1,350). Fix the Android bug, then test a version that sets clearer expectations about the paid plan.
3. **Hold Meta, Influencer and YouTube** at break-even, and improve targeting before scaling.
4. **Next experiment: onboarding,** the second-biggest leak, where every extra onboarded user costs €0 in ads.

## Approach

| Step | What I did | Where |
|---|---|---|
| 1. Business brief | Defined the stakeholder, questions and success criteria | [`docs/Business Brief.pdf`](docs/Business%20Brief.pdf) |
| 2. Cleaning | Profiled 7 tables and fixed 30 issues: inconsistent UTM, device and country labels, duplicates, day/month-swapped dates, test accounts, missing ad spend, USD spend, users in both test variants. Every fix is logged with the rows affected. | [`01_cleaning.ipynb`](notebooks/01_cleaning.ipynb), [`issues_log.csv`](data/clean/issues_log.csv) |
| 3. Funnel & channels | Built a channel column from UTM tags (last-touch attribution), then the funnel per channel and CTR, CPC, CPL, CAC and ROAS | [`02_analysis.ipynb`](notebooks/02_analysis.ipynb) (SQL in DuckDB) |
| 4. A/B test | Hypothesis, sample size and power, SRM check, two-proportion z-test, 95% confidence intervals, guardrail metrics, € impact | [`03_ab_test.ipynb`](notebooks/03_ab_test.ipynb), [case study page](ab-test-page/index.html) |
| 5. Dashboard | Exported model-ready tables, built a star-schema model with 28 DAX measures in Power BI, two report pages | [`04_powerbi_export.ipynb`](notebooks/04_powerbi_export.ipynb), [`data/powerbi/`](data/powerbi/) |

## Tools

Python (pandas, numpy, statsmodels, scipy) · SQL (DuckDB) · Power BI (Power Query, data modelling, DAX) · HTML/CSS/JavaScript for the case study page

## Repository structure

```
fluenta/
├── data/
│   ├── *.csv                   raw synthetic data (never edited)
│   ├── data_dictionary.md
│   ├── generate.py             script that generated the synthetic data
│   ├── clean/                  cleaned tables + issues_log.csv
│   └── powerbi/                model tables, theme, DAX list, .pbix, PDF
├── notebooks/
│   ├── 01_cleaning.ipynb
│   ├── 02_analysis.ipynb
│   ├── 03_ab_test.ipynb
│   └── 04_powerbi_export.ipynb
├── ab-test-page/               case study web page (GitHub Pages)
└── docs/                       business brief
```

## How to reproduce

```bash
pip install pandas numpy duckdb statsmodels scipy jupyter
cd notebooks
jupyter notebook   # run 01 → 04 in order
```

Open `data/powerbi/fluenta_dashboard.pbix` in Power BI Desktop (Windows) to explore the dashboard.

## Assumptions and limitations

- **LTV** assumes 73% month-1 → month-2 retention continues for monthly plans, that annual plans don't renew, and about 4% refunds.
- **Last-touch attribution** credits the signup session's channel, and may overcredit Google brand searches.
- The **budget shift** assumes Google's CAC rises 30% on extra spend.
- The **A/B results** cover iOS and web only. The test could reliably detect effects of about ±3.5 points.
- **All data is synthetic,** and Fluenta is a fictional company.

---

Built by **Adnan**, Data Analyst, Berlin · Portfolio project #3
