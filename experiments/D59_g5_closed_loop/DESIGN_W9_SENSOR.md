# D59, item W-9: white-balance error and vignetting in the sensor model (design note, written before the code)

2026-12-22. DEVELOPMENT; UNSCORED. No render. Plan: v2.1 §3.3 (sensor group), §3.6, W-9; decision G5-14.

## What will be built

Three new fields at the end of `SensorConfig` in `experiments/D47_g5_perception/sensor_noise.py` (simulator side), all off by default:

| Field | Meaning | Where it acts |
|---|---|---|
| `wb_error` (1, 1, 1) | the camera's white-balance gain per channel relative to the right one | digital, after the photosite, before the demosaic. A full pixel is clipped first, then multiplied |
| `corner_darkening` 0 | share of the light missing in the image corner | on the light, before photon noise, so the corners also get noisier |
| `vignette_centre` none | centre of the darkening, default the image centre | |

Shape of the darkening: cos^4-like, `1 / (1 + a r^2)^2`, with `a` set so that the corner has exactly the given loss (`ASSUMPTION`).

## Tests that decide whether it is done

- With the new fields at their defaults every output is byte-identical to the model of commit `71ecb71f`: all four levels, with and without
  exposure scaling, clipped pixels included. The hashes are made with the old file and stored before the change.
- The random stream is used in the same way with the fields on.
- Flat grey image: the channel ratios equal `wb_error`; centre and corner values equal the formula; relative noise in the corner grows
  as the square root of the lost light.
- **The held-out values are not used.** Tests run on flat arrays at 4 % and 10 %, never at 10-15 % / 20-30 % / 5 DN, and never through the
  estimator. No held-out level is defined.

## Source check (web pages read on 2026-12-22; no project information was sent)

| Plan value | Source | What it says | Verdict |
|---|---|---|---|
| corner darkening 20-30 % | Basler lens pages C125-0618-5M-P (6 mm) and C125-1218-5M-P (12 mm), https://docs.baslerweb.com/c125-0618-5m-p, https://docs.baslerweb.com/c125-1218-5m-p | relative illumination "at least 55 %" at full aperture F1.8, image circle 7.3 mm; nominal design values | `FACT` for the quote. 20-30 % is inside; the worst allowed case is 45 % |
| the same | Edmund Optics, "Sensor Relative Illumination, Roll Off and Vignetting" | search result text only: 57 % at a 2/3" corner, 72 % at a 1/2" corner; page refused (HTTP 403) | **unverified** |
| white-balance error 10-15 % per channel | Raspberry Pi camera tuning files imx477.json and imx296.json, field `ct_curve`, https://github.com/raspberrypi/libcamera (`src/ipa/rpi/vc4/data/`, branch `main`) | red/green and blue/green response at measured colour temperatures (below) | `INFERENCE`: the size is realistic |
| how a wrong gain acts | Basler, https://docs.baslerweb.com/balance-white | the ratio multiplies one channel; 1.2 gives +20 % | `FACT` for the quote |
| offset 5 DN | Basler, https://docs.baslerweb.com/black-level | the black level is a setting of the user, in steps of about 1 grey value; no default or typical error found | **no source for 5 DN**: stays `ASSUMPTION` |

From the tuning files (`FACT` for the numbers, own arithmetic): balance set for one light, scene lit by the next one in the table:

| Sensor | Set for | Lit by | Red | Blue |
|---|---|---|---|---|
| IMX477 | 5579 K | 4660 K | +9.4 % | -2.9 % |
| IMX477 | 4660 K | 3643 K | +19.8 % | -17.3 % |
| IMX296 | 5600 K | 4560 K | +17.2 % | -11.1 % |
| IMX296 | 4560 K | 3620 K | +21.6 % | -19.8 % |

- So 10-15 % is about what a 1000 K wrong setting does. It is not a worst case.
- **Red and blue go in opposite directions.** The plan says "10-15 % per channel" and gives no sign. A draw with the same sign for both
  is mostly a brightness change, or a green cast. The sign rule must be fixed before the freeze.
