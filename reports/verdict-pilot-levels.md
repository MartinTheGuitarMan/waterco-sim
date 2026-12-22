# Level pilot verdict: does study 1b's result hold up in a living organisation?

TLDR: **Finds the wear, not the pump**, because the pre-registered rules, applied once to 30 locked seeds with the method frozen, miss: P1: D 20 % detection; P1: right pump; P2: D 20 % detection; P2: D 20 % delay; P2: right pump.

Seeds 401-430, 720 runs of 140 days, arm L = study 1b's b-light. Invented station; no real data. Redrawn scenarios: 0 of 180.

Word: **Finds the wear, not the pump**. Bars missed: P1: D 20 % detection; P1: right pump; P2: D 20 % detection; P2: D 20 % delay; P2: right pump.

## P1 and P2 (arm L, company)

| Part | First wear | Second wear | Bar |
|---|---|---|---|
| D = 20 % detection, worn pump | 78 % (47/60, 0.66-0.87) | 87 % (52/60, 0.76-0.93) | >= 90 % |
| D = 20 % median delay | 6.7 d | 7.7 d | <= 7 d |
| D = 20 % detection, station | 100 % (60/60, 0.94-1.00) | 100 % (60/60, 0.94-1.00) | - |
| D = 10 % detection, worn pump | 83 % (50/60, 0.72-0.91) | 87 % (52/60, 0.76-0.93) | >= 70 % |
| D = 10 % median delay | 10.8 d | 11.1 d | <= 14 d |
| D = 10 % detection, station | 100 % (60/60, 0.94-1.00) | 98 % (59/60, 0.91-1.00) | - |
| D = 5 % detection, worn pump (probe) | 47 % (28/60, 0.35-0.59) | 65 % (39/60, 0.52-0.76) | - |
| Right pump | 57 % (93/162, 0.50-0.65) | 47 % (79/167, 0.40-0.55) | >= 90 % |
| False alarms per pump-month | 0.30 over 3024 | shared | <= 0.5 |

## Side by side

| Runs | D 20 % first | D 10 % first | right pump | station D 20 % | D 10 % second | false / pump-month | of which healthy runs | stale after repair |
|---|---|---|---|---|---|---|---|---|
| company, arm L | 78 % | 83 % | 57 % | 100 % | 87 % | 0.30 | 0.19 | 43 |
| company, arm R | 67 % | 58 % | 57 % | 90 % | 50 % | 0.15 | 0.04 | 2 |
| lab, arm L | 97 % | 98 % | 98 % | 100 % | 87 % | 0.16 | 0.16 | 70 |
| lab, arm R | 83 % | 60 % | 97 % | 87 % | 50 % | 0.05 | 0.05 | 5 |

## P3 what the company costs (lab minus company, points)

- D 20 % detection: 18 (a cost)
- D 10 % detection: 15 (a cost)
- right pump: 41 (a cost)

## P4 does the log help: falsified

## The link

4788 outages, 4369 could be judged, the labels swapped in 2133.

| Company runs | worn pump | station | right pump | lead |
|---|---|---|---|---|
| under 79 h lost | 71 % | 92 % | 59 % | 26.6 d |
| 79 h or more | 68 % | 88 % | 56 % | 24.2 d |

## Lead time over arm N (reported, not judged: the repair time is invented)

- D = 20 %: worn pump 29.1 d, station 30.3 d
- D = 10 %: worn pump 25.3 d, station 27.9 d
- D = 5 %: worn pump 16.8 d, station 21.8 d

## Front end

| Runs | M1 precision | M1 recall | M2 flow error | M3 right label | M7 references |
|---|---|---|---|---|---|
| company | 100 % | 97 % | 1.2 % | 53 % | 100 % |
| lab | 100 % | 100 % | 1.2 % | 91 % | 100 % |
