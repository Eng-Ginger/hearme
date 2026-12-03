# HearMe impact calculator: method, assumptions and sources

Live page: https://hearme-lab.vercel.app/impact.html (code: `apps/lab/src/impact/`, data:
`apps/lab/src/impact/presets.json`). **Estimate, not a prediction.**

![Impact calculator, Dubai preset](impact_dubai.png)

## Method

For each severity (fatal, serious, slight):

```
injuries avoided = pedestrian injuries per year
                 × share of vehicles carrying HearMe
                 × share of pedestrians carrying a receiver
                 × real-world effectiveness
```

- **Share of vehicles carrying HearMe** = (shared + delivery) × fleet % + private × private %, divided by
  all vehicles. If no vehicle numbers are entered (Great Britain preset), the page shows
  "Enter vehicle numbers" instead of results.
- **Share of pedestrians carrying a receiver** = (blind and low-vision people + other people using the
  free app) ÷ population. All blind and low-vision people count as receivers.
- **Upfront cost** = beacons for shared and private vehicles × beacon cost (delivery bikes use the
  rider-phone SDK: $0) + wristbands for blind and low-vision people without a smartphone × wristband
  cost. Nobody else gets a wristband; app users cost nothing.
- **Yearly benefit** = Σ injuries avoided per year × value of preventing that casualty.
- **Total benefit** = yearly benefit × years of use.
- **Cost per year** = upfront cost ÷ years of use.
- **Cost per injury avoided** = upfront cost ÷ injuries avoided over the years of use.
- **Benefit-to-cost ratio** = total benefit over the years of use ÷ upfront cost.
- **Cost per protected person** = upfront cost ÷ receivers.

Not counted: running costs, installation, maintenance, battery replacement, app development, and
any benefit to riders or to people other than pedestrians.

## Defaults and assumptions

| Input | Default | Why |
|---|---|---|
| Fleet vehicles with HearMe | 80% | Operators can be required to fit it (permit condition) |
| Private vehicles with HearMe | 30% | Voluntary, so much lower |
| Blind and low-vision people | 1% of population (**assumption**) | All are receivers. Context: 6.3% of Dubai residents aged 40+ have some vision impairment, 2.1% moderate or blind ([PMC9078847](https://pmc.ncbi.nlm.nih.gov/articles/PMC9078847/)) |
| Other people using the free app | 0% (slider up to 25%) | Cost $0 |
| Blind and low-vision people without a smartphone | 20% | Only they get a wristband |
| Real-world effectiveness | 50% (max 94%) | 94% is our simulation result. Real streets are worse: phones in pockets and bags, missed packets, people who do not react or ignore a warning, riders who do not yield. Our real two-phone test (4.2 dB scatter) already raised simulated conflicts |
| Beacon | $1; delivery bikes $0 | Added cost inside a vehicle that already has Bluetooth (`docs/bom.md`); delivery riders use the phone SDK |
| Wristband | $4 | |
| Years of use | 5 | |
| Value of preventing a casualty | fatal $2.4M, serious $275k, slight $20k | UK DfT RAS60001 (2012 prices, converted to US$) |

**Dubai pedestrian share is an assumption.** Dubai publishes e-scooter and bicycle casualties for all
road users, not pedestrians. We apply Great Britain's 2024 share: 218 of 1,390 e-scooter casualties
were pedestrians (15.7%). Dubai's "moderate" and "minor" injuries are counted as slight.

**Dubai private vehicles are permits, not counted vehicles.** The real number of private e-scooters
and e-bikes is unknown.

**Both sides must carry HearMe.** Because the formula multiplies vehicle adoption by receiver adoption,
low uptake on either side cuts the effect sharply.

## Results (as shown on the page)

Dubai with the defaults; Great Britain with test vehicle numbers (23,000 shared e-scooters, 0 delivery
bikes, 750,000 private e-scooters; these are test values, not published counts) and the defaults.

| Output | Dubai | Great Britain (test values) |
|---|---|---|
| Pedestrian injuries per year (fatal / serious / slight) | 1.57 / 2.67 / 37.95 | 1 / 59 / 158 |
| Share of vehicles / pedestrians carrying HearMe | 58.7% / 1.0% | 31.5% / 1.0% |
| Injuries avoided per year | 0.12 (0.00 / 0.01 / 0.11) | 0.34 (0.00 / 0.09 / 0.25) |
| Yearly benefit | $15k | $34k |
| Total benefit over 5 years | $77k | $171k |
| Upfront cost (beacons / wristbands) | $54k ($17k / $37k) | $782k ($243k / $539k) |
| Cost per year (5 years) | $11k | $156k |
| Cost per injury avoided (5 years) | $87k | $456k |
| Benefit-to-cost ratio (5-year benefit ÷ upfront cost) | 1.44 | 0.22 |
| Cost per protected person | $1.17 (45,800 receivers) | $1.16 (673,536 receivers) |

## Sources

| Number | Source |
|---|---|
| Dubai 2024: 10 deaths, 259 injuries (17 serious, 133 moderate, 109 minor) in 254 e-scooter and bicycle accidents | https://www.khaleejtimes.com/uae/dubai-10-deaths-254-e-scooter-bicycle-related-accidents-reported-in-2024 |
| GB 2024 pedestrians in e-scooter collisions: 1 killed, 59 serious, 158 slight (218 of 1,390 casualties) | https://www.gov.uk/government/statistics/reported-road-casualties-great-britain-e-scooter-factsheet-2024/reported-road-casualties-great-britain-e-scooter-factsheet-2024 |
| Dubai: about 65,000 delivery bike riders (RTA, Jan 2026) | https://www.magzter.com/hi/stories/newspaper/Gulf-News/NEW-SYSTEM-TO-MONITOR-DELIVERY-BIKE-RIDERS |
| Dubai: over 2,500 shared e-scooters (RTA, 2023) | https://www.mediaoffice.ae/en/news/2023/may/04-05/rta-launches-integrated-platform-for-monitoring-and-managing-soft-mobility-means-through-ec3 |
| Dubai: about 50,000 e-scooter permits (RTA, 2023) | https://mediaoffice.ae/en/news/2023/march/15-03/shared-e-scooter-trips-clock-1-million-in-2022-rta-said |
| Dubai population 4.58 million, end of 2025 | https://www.wam.ae/en/article/c1hd5qo-dubai-population-tops-4580-million-end-2025 |
| England and Wales mid-2024: 61,806,682 | https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/bulletins/populationestimatesforenglandandwales/mid2024 |
| Scotland mid-2024: 5,546,900 (first estimate) | https://nrscotland.gov.uk/publications/mid-2024-population-estimates |
| Value of preventing a casualty (RAS60001) | https://www.gov.uk/government/statistical-data-sets/ras60-average-value-of-preventing-road-accidents |
| Context: UAE major e-scooter accidents up 97% in 2025 (61 to 120) | https://www.thenationalnews.com/news/uae/2026/09/03/dubai-police-impound-more-than-13650-e-scooters-this-year-in-crackdown-on-reckless-riding/ |
| Context: 6.3% of Dubai residents aged 40+ have vision impairment or blindness | https://pmc.ncbi.nlm.nih.gov/articles/PMC9078847/ |

Population sets the number of receivers (blind and low-vision people and app users) and so the wristband cost.
