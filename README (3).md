# NBA Contract Value Model

Which NBA players are overpaid, which are underpaid, and which front offices spend their cap most efficiently? This model estimates each player's market value from on-court production and compares it with their actual 2026-27 salary, using live data that updates every time it runs.

![Contract value chart](contract_value.png)

## Results

<!-- Fill in after running -->
- **Market price of 1 VORP:** $X.XM
- **Most underpaid:** X (+$XM), X, X
- **Most overpaid:** X (−$XM), X, X
- **Most cap-efficient team:** X | **Least:** X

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
