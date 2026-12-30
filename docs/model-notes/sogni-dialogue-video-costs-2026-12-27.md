# Sogni dialogue-video cost table (5 s clip, no video refs, 1 Spark = $0.005, before subscriber discounts)

Sorted by low-res cost. Only models that can actually do the job — still + audio in, lip-synced talking out.
LTX-2.5 is excluded: it accepts the inputs but produced no lip movement in the 2026-12-26 test
(it stays the ambience-only `lip_sync: false` model). 2026-12-27.

| Rank | Model | Spark | Low-res 5 s | High-res 5 s | Notes |
|---|---|---|---|---|---|
| 1 | MiniMax H3 FastH3 Turbo ia2v | standard | 480p 20.7 (5.17 s min) | 1080p 2-stage 51.7 · 2K 82.7 | 4 Spark/s at 480p & 768p-class; +6/s two-stage 1080p, +12/s 2K; the current draft model |
| 2 | Seedance 2.0 Mini | premium | 720p 61.0 | no 1080p (max 720p) | 480p standard n/p (uncensored build 37.8) |
| 3 | Wan 3 | premium | 480p 70 | 1080p 280 | 14 / 28 / 56 Spark/s; 30 fps |
| 3 | HappyWan | premium | 480p 70 | 1080p 280 | 14 / 28 / 56 Spark/s; 2–45 s |
| 5 | Seedance 2.6 Flash | premium | 480p 80.05 promo (100.06 std) | 1080p 312.85 promo (391.06 std) | 20% launch promo to 31 Jan 2027 |
| 6 | HappyWan Prime | premium | 480p 95.2 | 1080p 392 | 19.04 / 39.2 / 78.4 Spark/s output |
| 7 | Seedance 2.5 | premium | 480p 144 | 1080p 796 | $0.14392 / 0.323568 / 0.796068 per s |
| 8 | Seedance 2.0 | premium | 720p 196.6 | 1080p 486.5 | no published 480p |
| 9 | Seedance 2.5 Flash | premium | 720p ≈197 | no 1080p (max 720p) | 480p n/p |
| 10 | Seedance 2.6 | premium | 720p 356.76 | 1080p 878.17 | no 480p; 4K 1,427 |

Basis: 5.0 s clip where published (H3 real min 5.17 s; a 6.58 s portrait clip on H3 Turbo = 26.3 Spark),
16:9 published rates. Premium = Premium Spark only (external-API model, not covered by Unlimited fair use).
Standard = open-weight, covered by Unlimited fair use.
Seedance 2.6 Flash prices include the 20% launch promo through 2027-01-31 07:59 PT; standard from Feb 1.
