# Autocall pricer

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

How much is an autocall worth, and where does its coupon come from? This project prices the note by Monte Carlo, checks the result with a second method that uses no random numbers, and shows what drives the coupon and the hedge.

**[Try it in your browser](https://victor-nicolas-fr.github.io/autocall-pricer/)**

An autocall is a note whose return depends on a stock. It pays a coupon as long as the stock holds up, ends early if the stock is above its starting level, and passes the loss on to the investor if the stock has fallen too far at maturity.

| Question | Answer for the reference note |
|---|---|
| What is it worth? | 103.24% of its nominal. The simulation gives 103.24% ± 0.05% |
| What coupon would make it worth exactly 100%? | 6.34% a year, instead of 8% |
| What does the investor risk? | An 11% chance of losing capital, 52% of it on average when that happens |
| How long does it last? | 2.6 years on average, with a 48% chance of ending after one year |
| Why is it hard to hedge? | The day before maturity, a note on one share may need a hedge of 22 shares |

**Reference note:** 5 years, one observation a year. Pays 8% a year if the stock is above 70% of its initial level; missed coupons are paid later. Ends early above 100%. Capital is protected at maturity as long as the stock is above 60%.<br>
**Market:** 20% volatility, 3% interest rate, 2% dividend yield.

## Results

### 1. The simulation agrees with an exact price

| Note | Exact price | Simulated price |
|---|---|---|
| Reference note (a Phoenix) | 103.24% | 103.24% ± 0.05% |
| Without the memory effect: missed coupons are lost | 102.18% | 102.18% ± 0.04% |
| Athena: coupons are only paid when the stock is above 100% | 96.48% | 96.49% ± 0.06% |
| Four observations a year | 101.47% | 101.46% ± 0.06% |
| 40% volatility | 87.84% | 87.86% ± 0.07% |

Instead of drawing paths, the exact method follows the probability distribution of the stock from one observation to the next. The two methods were written separately and share no code.

### 2. The textbook trick does not work here

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/1_sampling_dark.png">
  <img alt="Pricing error of three sampling methods, and average value of the note by group of paths" src="figures/1_sampling.png">
</picture>

Antithetic pairs are the usual way to reduce the error of a simulation: each path comes with its mirror image, in the hope that their errors cancel out. I planned to use them, then measured the gain: there is none.

The reason is in the product. An autocall is worth most when the stock stays flat or falls slightly, because a strong rise ends the note after a single coupon. So a good path is not balanced by a bad mirror image: the correlation between the two is −0.01, against −0.82 when simply holding the stock, where the trick does work.

Sobol points, which cover the possible scenarios evenly instead of at random, make the error 4 times smaller with 16,384 paths. Plain random draws would need 16 times more paths to do as well.

### 3. A high coupon is the price of a risk

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/2_fair_coupon_dark.png">
  <img alt="Fair coupon against volatility, and against correlation for three stocks" src="figures/2_fair_coupon.png">
</picture>

The fair coupon goes from 3.3% to 16.0% a year when volatility goes from 10% to 40%. When only the worst of three stocks counts, it also depends on how much they move together: 7.8% if they are 90% correlated, 11.1% if they are independent. The more the stocks go their own way, the more likely it is that one of them has fallen.

### 4. The hedge becomes unstable near the barrier

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/3_hedging_dark.png">
  <img alt="Value and delta of the note near the protection barrier, one year, one month and one day before maturity" src="figures/3_hedging.png">
</picture>

At maturity, a stock at 61% costs the investor nothing and a stock at 59% costs 41% of the capital. The bank that sold the note hedges by holding a number of shares equal to its delta, and this cliff makes the delta explode. One year before maturity it never exceeds 2. The day before, it reaches 22 at the barrier and is back to zero three points higher.

## Method

- **Model:** the stock follows a geometric Brownian motion under the risk-neutral probability, with constant volatility, interest rate and dividend yield. The formula is exact between two observations, so no intermediate step is needed.
- **Several stocks:** correlated moves come from a Cholesky decomposition, and only the worst stock counts.
- **Simulation:** 65,536 paths drawn from 16 independent sets of scrambled Sobol points. The margin of error comes from the spread between the 16 prices, with a Student distribution.
- **Exact price:** numerical integration on a grid cut exactly at the barriers, where the value jumps. It works for one stock only.
- **Fair coupon:** the price is a straight line in the coupon, so two valuations are enough to solve for it.

The equations are in [METHOD.md](METHOD.md).

## Limits

- **Volatility is constant.** Real option prices imply a higher volatility for large falls. This matters here, since a large fall is the main risk of the product.
- **The issuer never defaults.** An autocall is a debt of the bank that issues it. If the bank fails, the capital is lost whatever the stock does.
- **This is a theoretical value, not a quote.** The bank's margin and hedging costs are not included.
- **Probabilities are risk-neutral.** They are the ones that give a price. They do not forecast what will happen.

## Next step

Replace the constant volatility with a surface fitted to real option prices, and measure how much the price of the note changes.

## Run it

```bash
pip install -r requirements.txt      # Python 3.12
python run_pricer.py                 # about 15 s
python -m unittest discover tests    # 25 tests
```

Every result on this page is printed by `run_pricer.py` or visible in its figures. The web calculator is `docs/index.html`; two of the tests need [Node.js](https://nodejs.org) to compare it with the Python code, and are skipped without it.

## Code

```
run_pricer.py           the five questions of the study, one function each
src/produit.py          the note and what it pays on a given path
src/monte_carlo.py      random draws, stock paths, simulated price and its margin of error
src/exact.py            the price without random numbers
src/analyse.py          fair coupon, comparison of the sampling methods, delta near maturity
src/figures.py          the three figures above, for light and dark themes
docs/                   the web calculator, a separate implementation in JavaScript
tests/                  25 tests
```

Comments in the code are in French.

---

Research project, not investment advice.
