# NBA Contract Value Model

Which NBA players are overpaid, which are underpaid, and which front offices spend their cap most efficiently? This model estimates each player's market value from on-court production and compares it with their actual 2026-27 salary, using live data that updates every time it runs.

<img width="2250" height="1125" alt="contract_value" src="https://github.com/user-attachments/assets/eb15a271-377b-4dea-85c9-35f3d595efd5" />


## Results

Undervalued 155  |  Fair 131  |  Overvalued 122

Most underpaid
                 Player Team  Age  Impact Salary  Value Surplus     Verdict Agree
      Victor Wembanyama  SAS   23     9.9 $16.9M $81.4M +$64.5M UNDERVALUED   5/5
          Neemias Queta  BOS   27     4.7  $2.7M $39.5M +$36.8M UNDERVALUED   5/5
Shai Gilgeous-Alexander  OKC   28     7.9 $40.8M $76.5M +$35.7M UNDERVALUED   4/5
           LeBron James  PHI   42     2.0  $3.9M $31.9M +$28.0M UNDERVALUED   5/5
          Amen Thompson  HOU   24     2.4 $12.3M $38.3M +$26.1M UNDERVALUED   5/5
          Ajay Mitchell  OKC   24     2.4  $2.9M $28.5M +$25.6M UNDERVALUED   5/5
        Donovan Clingan  POR   22     3.0  $7.5M $32.7M +$25.1M UNDERVALUED   5/5
           Kon Knueppel  CHO   21     2.8 $10.5M $35.4M +$24.9M UNDERVALUED   5/5
            Deni Avdija  POR   26     2.6 $13.1M $36.5M +$23.4M UNDERVALUED   4/5
            Cam Spencer  MEM   26     2.3  $2.4M $25.2M +$22.8M UNDERVALUED   5/5
         Ausar Thompson  DET   24     3.2 $11.1M $33.7M +$22.6M UNDERVALUED   5/5
              Zach Edey  MEM   24     3.4  $6.3M $28.8M +$22.4M UNDERVALUED   5/5
         Stephon Castle  SAS   22     2.4 $10.0M $32.0M +$22.0M UNDERVALUED   5/5
              Ty Jerome  MEM   29     2.8  $9.2M $30.5M +$21.3M UNDERVALUED   5/5
        Moussa DiabatÃ©  CHO   25     1.5  $2.5M $23.1M +$20.6M UNDERVALUED   5/5 

Most overpaid
                  Player Team  Age  Impact Salary  Value Surplus    Verdict Agree
             Zach LaVine  SAC   31    -2.2 $49.0M  $2.2M -$46.8M OVERVALUED   5/5
       Jaren Jackson Jr.  UTA   27    -0.6 $49.0M $11.7M -$37.3M OVERVALUED   4/5
          Darius Garland  LAC   27    -1.3 $42.2M  $6.8M -$35.4M OVERVALUED   5/5
        Domantas Sabonis  SAC   30    -0.8 $45.5M $10.5M -$35.0M OVERVALUED   5/5
              Trae Young  WAS   28    -0.2 $49.5M $14.7M -$34.8M OVERVALUED   5/5
Kentavious Caldwell-Pope  PHI   33    -1.3 $40.4M  $5.6M -$34.8M OVERVALUED   5/5
             Jalen Green  NOP   24    -2.6 $36.3M  $2.2M -$34.0M OVERVALUED   5/5
               Ja Morant  POR   27    -0.8 $42.2M  $9.9M -$32.3M OVERVALUED   5/5
            Jordan Poole  NOP   27    -2.3 $34.0M  $2.2M -$31.8M OVERVALUED   5/5
            Devin Booker  PHO   30     1.3 $57.1M $27.3M -$29.8M OVERVALUED   5/5
           Anthony Davis  WAS   33     1.6 $58.5M $28.7M -$29.7M OVERVALUED   5/5
           Pascal Siakam  IND   32     0.3 $48.9M $19.3M -$29.6M OVERVALUED   4/5
            Jaylen Brown  PHI   30     1.3 $57.1M $27.6M -$29.5M OVERVALUED   5/5
          Draymond Green  GSW   36    -2.1 $27.7M  $2.2M -$25.5M OVERVALUED   5/5
          Brandon Ingram  LAC   29    -0.3 $40.0M $15.1M -$24.9M OVERVALUED   5/5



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
