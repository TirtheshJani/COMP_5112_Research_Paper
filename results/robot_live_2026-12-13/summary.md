# Live Robot Session Summary (2026-12-13)

- **Duration:** 136.6 s (2026-12-13T23:02:36.599000+00:00 to 2026-12-13T23:04:53.220000+00:00)
- **Source:** Live SSE stream (`http://127.0.0.1:8765/events`) from `jigsaw-demo --mode robot --host reachy-mini.local`
- **Frames processed by vision stage:** 405
  - Vision stage rejections (`grid is None`): 265 ({'no_grid': 259, 'no_window': 4, 'low_contrast': 2})
  - Frames reaching decoder (`grid is not None`): 140 ({'no_match': 25, 'no_window': 35, 'read': 40, 'inconsistent': 4, 'off_puzzle': 36})
- **Accepted `read` frames:** 40/405 (9.88%, 95% Wilson 7.34% to 13.17%) of all frames; 40/140 (28.57%, 95% Wilson 21.74% to 36.55%) of grid-extracted frames
- **Announcements (3 consecutive agreeing frames):** 12 across 11 unique pieces [(1, 1), (1, 5), (2, 2), (2, 5), (3, 3), (4, 3), (5, 1), (5, 2), (5, 5), (6, 1), (6, 3)]
- **Give-ups (15 frames without result):** 3
- **Wrong reads observed:** 0 of 12 announcements (0.00%, Wilson 0.00% to 24.25%) and 0 of 40 read frames (0.00%, Wilson 0.00% to 8.76%)

## Announcements

| # | Row | Col | Turn | Text | Snapshot |
|---|---|---|---|---|---|
| 1 | 2 | 2 | 3 | Row 2, column 2. Turn it a quarter turn to the right. | 20261213T230236_603_announce_r1_c1_t3.jpg |
| 2 | 1 | 1 | 0 | Row 1, column 1. It is the right way up. | 20261213T230240_643_announce_r0_c0_t0.jpg |
| 3 | 5 | 1 | 1 | Row 5, column 1. Turn it a quarter turn to the left. | 20261213T230246_010_announce_r4_c0_t1.jpg |
| 4 | 5 | 1 | 1 | Row 5, column 1. Turn it a quarter turn to the left. | 20261213T230252_349_announce_r4_c0_t1.jpg |
| 5 | 5 | 5 | 1 | Row 5, column 5. Turn it a quarter turn to the left. | 20261213T230303_228_announce_r4_c4_t1.jpg |
| 6 | 6 | 3 | 1 | Row 6, column 3. Turn it a quarter turn to the left. | 20261213T230311_721_announce_r5_c2_t1.jpg |
| 7 | 6 | 1 | 3 | Row 6, column 1. Turn it a quarter turn to the right. | 20261213T230340_290_announce_r5_c0_t3.jpg |
| 8 | 3 | 3 | 1 | Row 3, column 3. Turn it a quarter turn to the left. | 20261213T230350_211_announce_r2_c2_t1.jpg |
| 9 | 4 | 3 | 0 | Row 4, column 3. It is the right way up. | 20261213T230402_261_announce_r3_c2_t0.jpg |
| 10 | 2 | 5 | 1 | Row 2, column 5. Turn it a quarter turn to the left. | 20261213T230408_990_announce_r1_c4_t1.jpg |
| 11 | 1 | 5 | 3 | Row 1, column 5. Turn it a quarter turn to the right. | 20261213T230440_568_announce_r0_c4_t3.jpg |
| 12 | 5 | 2 | 1 | Row 5, column 2. Turn it a quarter turn to the left. | 20261213T230449_724_announce_r4_c1_t1.jpg |
