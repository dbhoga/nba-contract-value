[README nba-contract-value.md](https://github.com/user-attachments/files/36067699/README.nba-contract-value.md)
# NBA Contract Value Model

Which NBA players are overpaid, which are underpaid, and which front offices spend their cap most efficiently? This model estimates each player's market value from on-court production and compares it with their actual 2026-27 salary, using live data that updates every time it runs.


<img width="2250" height="1125" alt="contract_value" src="https://github.com/user-attachments/assets/9876738d-63ed-4958-9da0-89f95d38c306" />


## Results (2026-27 season)

Of 408 qualified players, the model rates **155 undervalued**, **131 fair**, and **122 overvalued**.

### Most underpaid

| Player | Team | Salary | Est. value | Surplus |
|---|---|---:|---:|---:|
| Victor Wembanyama | SAS | $16.9M | $81.4M | **+$64.5M** |
| Neemias Queta | BOS | $2.7M | $39.5M | **+$36.8M** |
| Shai Gilgeous-Alexander | OKC | $40.8M | $76.5M | **+$35.7M** |
| LeBron James | PHI | $3.9M | $31.9M | **+$28.0M** |
| Amen Thompson | HOU | $12.3M | $38.3M | **+$26.1M** |
| Ajay Mitchell | OKC | $2.9M | $28.5M | **+$25.6M** |
| Donovan Clingan | POR | $7.5M | $32.7M | **+$25.1M** |
| Kon Knueppel | CHO | $10.5M | $35.4M | **+$24.9M** |
| Deni Avdija | POR | $13.1M | $36.5M | **+$23.4M** |
| Cam Spencer | MEM | $2.4M | $25.2M | **+$22.8M** |

### Most overpaid

| Player | Team | Salary | Est. value | Surplus |
|---|---|---:|---:|---:|
| Zach LaVine | SAC | $49.0M | $2.2M | **−$46.8M** |
| Jaren Jackson Jr. | UTA | $49.0M | $11.7M | **−$37.3M** |
| Darius Garland | LAC | $42.2M | $6.8M | **−$35.4M** |
| Domantas Sabonis | SAC | $45.5M | $10.5M | **−$35.0M** |
| Trae Young | WAS | $49.5M | $14.7M | **−$34.8M** |
| Kentavious Caldwell-Pope | PHI | $40.4M | $5.6M | **−$34.8M** |
| Jalen Green | NOP | $36.3M | $2.2M | **−$34.0M** |
| Ja Morant | POR | $42.2M | $9.9M | **−$32.3M** |
| Jordan Poole | NOP | $34.0M | $2.2M | **−$31.8M** |
| Devin Booker | PHO | $57.1M | $27.3M | **−$29.8M** |

Full results for every player are in [`player_values_2027.csv`](player_values_2027.csv).

### What stands out

- **Rookie contracts are the biggest bargains.** Wembanyama, Clingan, Knueppel, Castle, and Edey all produce like near-max players while paid on the fixed rookie scale.
- **The max contract is a price ceiling.** Shai Gilgeous-Alexander is worth about $76M but can't legally be paid more than the max, so even superstars on max deals show up as underpaid.
- **Overpaid players mostly signed big deals before declining.** LaVine, Sabonis, and Garland are being paid for past production. That lagged pricing is the biggest source of cap inefficiency in the league.
- **Veterans on minimum-style deals are a market inefficiency.** LeBron at $3.9M is one of the best values in the league at 42.

## How it works

The model uses the same idea economists use to value labor: a worker should be paid their marginal revenue product. In the NBA, that's roughly how much they add to winning.

1. **Data.** Pulls 2026-27 salaries, plus advanced stats and every team's on/off splits for this season and last, from Basketball-Reference. Blending two seasons keeps early-season hot or cold streaks from dominating.

2. **Impact rating.** Five measures of player impact, each standardized and blended (minutes-weighted):

   | Metric | Weight | What it captures |
   |---|---|---|
   | Box Plus/Minus | 30% | Box-score production relative to an average player |
   | Win Shares/48 | 25% | Wins credited per 48 minutes |
   | On-court +/- per 100 | 15% | Team net rating while he plays |
   | On/off offensive rating | 15% | How much better the offense is with him on vs. off |
   | On/off defensive rating | 15% | How many fewer points opponents score with him on |

   On/off numbers are noisy in small samples, so they're shrunk toward zero based on minutes played (`minutes / (minutes + 1000)`).

3. **Price of production.** The impact rating converts to projected VORP over a 70-game season. League-wide, teams spend a set amount above minimum salaries to buy a set amount of VORP, which gives the market price of 1 VORP:

   `$ per VORP = (total payroll − players × replacement salary) / total VORP`

4. **Player value.** Replacement salary + projected VORP × $ per VORP. Surplus is value minus actual salary.

5. **Verdict.** A player is **UNDERVALUED** or **OVERVALUED** when the gap is at least $3M and 15% of salary. Otherwise he's **FAIR**. The model also values every player separately under each of the five metrics. Confidence reflects how many of those agree with the verdict (5/5 = high, 4/5 = medium).

## Economic takeaways

- **Rookie contracts create huge surplus.** Draft picks are paid on a fixed scale regardless of performance, which is why good young players dominate the underpaid list.
- **Max contracts cap superstar wages.** The best players are often worth more than the league's maximum salary allows, which is a binding price ceiling.
- **Overpaid players are usually older veterans** whose contracts were signed for past production, a lagged-pricing effect.

## Run it

```bash
pip install -r requirements.txt
python contract_value.py                     # full league report + chart
python contract_value.py "Jokic" "Tatum"     # detailed card for specific players
```

The first run downloads about 60 team on/off pages and takes a few minutes. Data is cached in `data/` after the first run. Use `python contract_value.py --refresh` to pull the latest numbers. Full results are saved to `player_values_<season>.csv`.

## Limitations

- Box metrics undervalue defense, and on/off metrics depend on teammates and lineups. Blending them offsets each one's blind spots but doesn't remove them.
- Players with fewer than 20 combined games across the two seasons are excluded, which removes most long-term injuries.
- Value is measured in wins only. Ticket sales, jerseys, and star power aren't counted.

## Tools

Python, pandas, NumPy, requests, matplotlib

Data: [Basketball-Reference](https://www.basketball-reference.com)
