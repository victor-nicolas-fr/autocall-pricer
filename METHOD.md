# Method

How the note is priced, and why each choice was made. Results are in the [README](README.md).

## 1. The note

All levels are fractions of the initial stock price. The stock is observed on dates $t_1 < \dots < t_n$, separated by $\Delta$ years. On date $k$, in this order:

1. **Coupon.** If $S_k \ge B_c$, the note pays $c\Delta$, where $c$ is the yearly coupon. With the memory effect, it also pays the coupons missed since the last payment.
2. **Early redemption.** If $S_k \ge B_a$ and this is not the last date, the note pays back 1 and ends.
3. **Capital, on the last date only.** The note pays back 1 if $S_n \ge B_p$, and $S_n$ otherwise.

A **Phoenix** has a low coupon barrier $B_c$. An **Athena** has $B_c = B_a$ with memory, so all coupons are paid at once when the note ends early. When the note depends on several stocks, $S_k$ is the level of the worst one.

## 2. The model

Under the risk-neutral probability, a stock with volatility $\sigma$ and dividend yield $q$ grows on average at the rate $r - q$:

```math
S_{k+1} = S_k \, \exp\left( \left( r - q - \frac{\sigma^2}{2} \right) \Delta + \sigma \sqrt{\Delta} \, Z_{k+1} \right), \qquad Z_{k+1} \sim \mathcal{N}(0, 1)
```

This formula is exact whatever the size of $\Delta$, so there is no need to simulate the days between two observations. For several stocks, independent draws $Z$ are turned into correlated ones with $LZ$, where $L$ is the Cholesky factor of the correlation matrix ($L L^\top = C$).

The price is the average of all payments, each discounted by $e^{-r t_k}$.

## 3. Simulated price

**Plain draws.** With $N$ random paths, the error decreases like $1 / \sqrt{N}$: dividing it by 2 takes 4 times more paths.

**Antithetic pairs.** Each draw $Z$ is used with its opposite $-Z$. If $f$ is the value of the note on a path,

```math
\mathrm{Var}_{\text{antithetic}} = (1 + \rho) \, \mathrm{Var}_{\text{plain}}, \qquad \rho = \mathrm{corr}\big( f(Z), f(-Z) \big)
```

The gain is large when $\rho$ is close to $-1$, which happens when the value always rises with the stock. For the reference note $\rho = -0.006$: no gain.

**Sobol points.** They are built to cover the space evenly, without gaps or clusters, then shuffled at random so that the average remains unbiased.

**Margin of error.** Sobol points are not independent of each other, so the usual formula (standard deviation divided by $\sqrt{N}$) does not apply. The simulation is therefore run on 16 independent sets of points. If $s$ is the standard deviation of the 16 prices, the 95% interval is

```math
\bar{P} \pm 2.13 \, \frac{s}{\sqrt{16}}
```

where 2.13 comes from the Student distribution with 15 degrees of freedom. A test repeats the simulation 150 times and checks that the interval contains the exact price about 95% of the time.

## 4. Exact price

For a single stock, the price can be computed without drawing anything. Two functions of $x = \ln S$ are followed from date to date:

- $p(x)$, the probability density of the stock over the cases where the note is still alive;
- $m(x)$, the same density multiplied by the average number of coupons owed at this level.

On each date:

1. One more coupon is owed: $m \leftarrow m + p$. Without memory, $m \leftarrow p$.
2. Coupons are paid: add $e^{-r t_k} c \Delta \int_{\ln B_c}^{\infty} m$ to the price, then set $m = 0$ above $\ln B_c$.
3. The note may end early: add $e^{-r t_k} \int_{\ln B_a}^{\infty} p$ to the price, then set $p = m = 0$ above $\ln B_a$.
4. The stock moves until the next date. With $\varphi$ the normal density of mean $(r - q - \sigma^2/2)\Delta$ and variance $\sigma^2 \Delta$,

```math
p(y) \leftarrow \int p(x) \, \varphi(y - x) \, dx, \qquad m(y) \leftarrow \int m(x) \, \varphi(y - x) \, dx
```

On the last date, step 3 is replaced by the repayment of the capital.

**Why one function is enough for the memory effect.** One would expect to need a separate density for each possible number of missed coupons. But the payment is proportional to the number of coupons owed, so their average at each level is all that matters.

**Why the grid is cut at the barriers.** The functions are smooth everywhere except at the barriers, where they jump. Cutting the grid exactly there, with 8 Gauss-Legendre points in each interval, removes the main source of error: changing the grid moves the price by less than $10^{-10}$.

**Why one stock only.** The reference note needs 336 points. Three stocks would need $336^3$, about 38 million.

## 5. Fair coupon

The price is a straight line in the coupon: $P(c) = A + B c$, where $A$ is the value of the capital and $B$ the value of a coupon of 1 a year. Two valuations give $A$ and $B$, then

```math
c^* = \frac{1 - A}{B}
```

With several stocks, both valuations use the same paths, so the line is exact for the simulated price too.

## 6. Delta near the protection barrier

At maturity, the value jumps by $1 - B_p$ when the stock crosses the barrier. A short time $\tau$ before, this jump is spread over a width of about $B_p \sigma \sqrt{\tau}$. In about half of the cases the stock also ends below the barrier, where the note moves like the stock. The steepest slope is therefore close to

```math
\text{delta} \approx \frac{1 - B_p}{B_p \, \sigma \sqrt{2 \pi \tau}} + \frac{1}{2}
```

| Time left | Formula | Computed |
|---|---|---|
| 1 month | 5.1 | 5.1 |
| 1 day | 21.6 | 21.6 |

The delta grows like $1 / \sqrt{\tau}$, without limit, and such a hedge cannot be traded in practice. The usual answer is to hedge a slightly different note, always worth at least as much as the real one: the jump at 60% is replaced by a steep but steady slope that starts a little below 60%. The difference in price is a safety margin, paid by the client.

## 7. How the code is checked

| What | Compared with |
|---|---|
| Rules of the note | payments computed by hand |
| Simulated price | the exact price, on very different notes |
| Exact price | the Black-Scholes formulas, when there is a single observation |
| No risk at all | a zero-coupon bond: 86.07% after five years at 3% |
| The stock itself | its starting price: once discounted, and with dividends, it must earn nothing on average |
| Three stocks that always move together | the same note on one stock |
| Two stocks both above the barrier | the bivariate normal distribution |
| Web calculator | the Python code: exact prices agree to nine decimals |
