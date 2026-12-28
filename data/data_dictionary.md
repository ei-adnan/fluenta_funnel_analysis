# Fluenta dataset: data dictionary

Fictional language-learning subscription app (SYNTHETIC data). 7-day free trial, then €9.99/month or €59.99/year.
Period: 2026-01-01 to 2026-06-30 (data cutoff 2026-06-30 23:59:59). All timestamps are UTC.
Markets: DE, GB, FR, ES, IT, NL, PL.

## Funnel
visit (session) -> signup (user) -> onboarding completed -> paywall viewed -> trial started -> paid (after 7 days)

## Tables

### sessions.csv (one row per landing session)
| column | notes |
|---|---|
| session_id | session key |
| session_ts | session start |
| visitor_id | cookie id (cookies reset, so NOT a reliable person key) |
| user_id | filled only if the visitor signed up in this session |
| utm_source, utm_medium, utm_campaign | marketing tags; utm_campaign matches campaign_id |
| device | ios / android / web |
| country | visitor country |
| landing_page | first page of the session |

### users.csv (one row per signed-up user)
user_id, signup_ts, signup_method, device, country, onboarding_completed_ts, paywall_viewed_ts, trial_start_ts, paid_ts, trial_cancelled_ts.
A null timestamp means the user did not reach that stage (or the outcome was not known yet at the cutoff).

### experiment_assignments.csv
A/B test `paywall_social_proof_v1`: control = current paywall, treatment = paywall with customer reviews / social proof.
Runs 2026-05-04 to 2026-06-14. Users are assigned when they view the paywall.
Intended split: 50/50. Primary metric: paywall -> trial start. Check the guardrails too.

### payments.csv
payment_id, user_id, payment_ts, plan, amount_eur, status (success / refunded). Contains first payments and the month-2 renewal for monthly plans only.

### campaigns.csv
campaign_id, campaign_name, channel, objective, start_date, end_date, daily_budget_eur (average).

### ad_spend_daily.csv
date, campaign_id, impressions, clicks, spend, currency.

### fx_rates.csv
Monthly EUR per 1 USD.

## Notes
- Channel is not stored as a clean column. You derive it from utm_source / utm_medium / utm_campaign and campaigns.csv.
- Organic search and paid search can share the same utm_source. Use utm_medium and utm_campaign to tell them apart.
- Cost per acquisition needs spend (ad_spend_daily) joined to paid users (via sessions -> users -> payments).
- This data is intentionally messy. Profile each table before trusting it.
