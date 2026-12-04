# Fire activity and PM2.5: findings (burning season 16 Sept - 15 Dec, 2015-2019)

Method: daily VIIRS (375 m) active-fire detections for a box over north-west India (73.8-77.6 E, 27.6-32.6 N; includes part of Pakistan), filtered to vegetation-type, non-low-confidence detections and assigned to days in Indian time. Lagged association with log PM2.5 (CPCB-style 24-hour means) per city, adjusted for temperature, humidity, wind speed, rain, a quadratic seasonal trend and year. The Diwali window (1 day before to 3 days after) is excluded in the careful version.

- Raw correlations are high in the north (Delhi 0.46-0.60, Lucknow 0.37-0.54, Amritsar 0.40-0.46) but also present in the south (Bengaluru, Chennai, Hyderabad 0.15-0.26), so much of the raw association is shared seasonality.
- After adjustment (Diwali excluded), northern cities show weak-to-moderate positive associations at lags of about 1-3 days: Delhi 0.12-0.13 (lags 1-2), Amritsar 0.28-0.32 (lags 1-2), Lucknow 0.12-0.17 (lags 1-3), Patna 0.14-0.20 (lags 2-3). Southern control cities are near zero (at most 0.12).
- Excluding the Diwali window changes the correlations by 0.05 or less.
- Delhi, lag 1, per season: positive in all five years (0.10-0.35).
- Delhi, median PM2.5 by wind direction: high-fire days are dirtier than low-fire days, but north-westerly wind does not add to it on high-fire days (175 vs 169 ug/m3). This comparison is not adjusted for season and is inconclusive.
- Limitations: 1-5 seasons per city (Mumbai has one and is not interpreted); autocorrelated series and no significance tests; fire counts are a proxy for smoke; no boundary-layer height or local-emission controls; the region box includes parts of Pakistan. The results show association, not causation.