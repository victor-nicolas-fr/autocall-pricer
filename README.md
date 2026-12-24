# Autocall pricer

![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

Prices autocall notes by Monte Carlo, and checks the result with a second method that uses no random numbers.

An autocall is a note whose return depends on a stock. It pays a coupon as long as the stock holds up, ends early if the stock is above its starting level, and passes the loss on to the investor if the stock has fallen too far at maturity.

| Five-year note paying 8% a year | Result |
|---|---|
| Exact price | 103.24% of the nominal |
| Simulated price | 103.24% ± 0.05% |
| Coupon that would make it worth exactly 100% | 6.34% a year |
| Chance of losing capital | 11% |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/2_fair_coupon_dark.png">
  <img alt="Fair coupon against volatility, and against correlation for three stocks" src="figures/2_fair_coupon.png">
</picture>

## Run it

```bash
pip install -r requirements.txt      # Python 3.12
python run_pricer.py                 # about 15 s
python -m unittest discover tests    # 21 tests
```

Comments in the code are in French.

**Coming next:** a web calculator and a note on the method.

---

Research project, not investment advice.
