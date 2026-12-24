"use strict";
/*
 * Moteur de calcul de la page web. Il ne partage aucune ligne avec le moteur Python :
 * tests/test_calculateur.py verifie que les deux donnent le meme prix.
 *
 * Parametres p, en parts (1 = 100 %) et par an :
 *   T maturite, f observations par an, first numero de la premiere date de rappel possible,
 *   ac, cb, pb barrieres d'autocall, de coupon et de protection, cpn coupon, mem effet memoire,
 *   vol volatilite, r taux, q dividende, n nombre d'actions, rho correlation,
 *   sims nombre de chemins, seed graine du hasard.
 */

/* Matrice L telle que L * L' = correlations. Renvoie null si la correlation est impossible. */
function cholesky(n, rho) {
  const L = Array.from({ length: n }, () => new Float64Array(n));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let s = i === j ? 1 : rho;
      for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      if (i === j) {
        if (s <= 1e-12) return null;
        L[i][i] = Math.sqrt(s);
      } else {
        L[i][j] = s / L[j][j];
      }
    }
  }
  return L;
}

/* Tirages N(0,1) reproductibles : generateur mulberry32, puis formule de Box-Muller. */
function normalGenerator(seed) {
  let a = seed >>> 0, spare = null;
  const uniform = () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return () => {
    if (spare !== null) { const s = spare; spare = null; return s; }
    let u = 0;
    while (u === 0) u = uniform();
    const radius = Math.sqrt(-2 * Math.log(u)), angle = 2 * Math.PI * uniform();
    spare = radius * Math.sin(angle);
    return radius * Math.cos(angle);
  };
}

/* Prix par simulation, sur une ou plusieurs actions (la plus en retard compte). */
function simulate(p) {
  const N = Math.round(p.T * p.f), dt = 1 / p.f, L = cholesky(p.n, p.rho);
  if (!L) return null;
  const normal = normalGenerator(p.seed);
  const drift = (p.r - p.q - p.vol * p.vol / 2) * dt, shock = p.vol * Math.sqrt(dt);
  const Z = new Float64Array(p.n), X = new Float64Array(p.n);
  const redeemed = new Float64Array(N + 1);  // [k] : rembourse a 100 % a la date k
  let losses = 0, lossSum = 0, lifeSum = 0, sum = 0, sumSq = 0, capitalSum = 0, couponSum = 0;
  const curve = [], step = Math.max(1, Math.floor(p.sims / 60));

  for (let m = 1; m <= p.sims; m++) {
    X.fill(0);
    let missed = 0, coupons = 0, capital = 0;
    for (let k = 1; k <= N; k++) {
      for (let j = 0; j < p.n; j++) Z[j] = normal();
      let worst = Infinity;
      for (let j = 0; j < p.n; j++) {
        let y = 0;
        for (let i = 0; i <= j; i++) y += L[j][i] * Z[i];
        X[j] += drift + shock * y;
        worst = Math.min(worst, X[j]);
      }
      const level = Math.exp(worst), discount = Math.exp(-p.r * k * dt);
      if (level >= p.cb) { coupons += discount * dt * (1 + missed); missed = 0; }
      else if (p.mem) missed++;

      const called = k < N && k >= p.first && level >= p.ac;
      if (called || k === N) {
        const intact = called || level >= p.pb;
        capital = discount * (intact ? 1 : level);
        if (intact) redeemed[k]++;
        else { losses++; lossSum += 1 - level; }
        lifeSum += k * dt;
        break;
      }
    }
    const value = capital + p.cpn * coupons;
    sum += value; sumSq += value * value; capitalSum += capital; couponSum += coupons;
    if (m % step === 0 || m === p.sims) curve.push([m, sum / m]);
  }

  const price = sum / p.sims;
  const variance = (sumSq / p.sims - price * price) * p.sims / (p.sims - 1);
  return {
    price, curve,
    margin: 1.96 * Math.sqrt(Math.max(0, variance) / p.sims),
    redeemed: Array.from(redeemed, c => c / p.sims),
    lossProbability: losses / p.sims,
    averageLoss: losses ? lossSum / losses : 0,
    life: lifeSum / p.sims,
    fairCoupon: (p.sims - capitalSum) / couponSum
  };
}

/* Prix sans hasard, pour une seule action : on suit la loi de probabilite de date en date. */
function exactPrice(p) {
  if (p.n !== 1) return null;
  const N = Math.round(p.T * p.f), dt = 1 / p.f, T = N * dt, mu = p.r - p.q - p.vol * p.vol / 2;
  const half = 9 * p.vol * Math.sqrt(T) + Math.abs(mu) * T, step = p.vol * Math.sqrt(dt);

  // grille coupee sur les barrieres, 8 points de Gauss-Legendre par intervalle
  const gauss = [0.1834346424956498, 0.5255324099163290, 0.7966664774136267, 0.9602898564975363];
  const weight = [0.3626837833783620, 0.3137066458778873, 0.2223810344533745, 0.1012285362903763];
  const cuts = [-half, half];
  for (const b of [p.ac, p.cb, p.pb]) if (b > 0 && Math.abs(Math.log(b)) < half) cuts.push(Math.log(b));
  cuts.sort((a, b) => a - b);
  const x = [], w = [];
  for (let c = 1; c < cuts.length; c++) {
    const width = cuts[c] - cuts[c - 1];
    if (width < 1e-12) continue;  // deux barrieres identiques
    const parts = Math.ceil(width / step), h = width / parts / 2;
    for (let i = 0; i < parts; i++) {
      const middle = cuts[c - 1] + (2 * i + 1) * h;
      for (let g = 0; g < 4; g++) {
        x.push(middle - h * gauss[g], middle + h * gauss[g]);
        w.push(h * weight[g], h * weight[g]);
      }
    }
  }
  const size = x.length, level = x.map(Math.exp), scale = 1 / (p.vol * Math.sqrt(2 * Math.PI * dt));
  const density = d => scale * Math.exp(-((d - mu * dt) ** 2) / (2 * p.vol * p.vol * dt));

  // move[i * size + j] : probabilite de passer du point i au point j en une periode
  const move = new Float64Array(N > 1 ? size * size : 0);
  for (let i = 0, c = 0; N > 1 && i < size; i++) {
    for (let j = 0; j < size; j++) move[c++] = density(x[j] - x[i]) * w[j];
  }

  let alive = Float64Array.from(x, (xi, i) => density(xi) * w[i]);  // probabilite de chaque niveau
  let owed = new Float64Array(size);                                // coupons en attente, fois alive
  let capital = 0, coupons = 0;
  for (let k = 1; k <= N; k++) {
    const discount = Math.exp(-p.r * k * dt);
    for (let i = 0; i < size; i++) {
      owed[i] = p.mem ? owed[i] + alive[i] : alive[i];
      if (level[i] >= p.cb) { coupons += discount * dt * owed[i]; owed[i] = 0; }
      if (k === N) capital += discount * alive[i] * (level[i] >= p.pb ? 1 : level[i]);
      else if (k >= p.first && level[i] >= p.ac) { capital += discount * alive[i]; alive[i] = owed[i] = 0; }
    }
    if (k === N) break;
    const nextAlive = new Float64Array(size), nextOwed = new Float64Array(size);
    for (let i = 0; i < size; i++) {
      if (alive[i] < 1e-18) continue;
      for (let j = 0, c = i * size; j < size; j++, c++) {
        nextAlive[j] += alive[i] * move[c];
        nextOwed[j] += owed[i] * move[c];
      }
    }
    alive = nextAlive; owed = nextOwed;
  }
  return { price: capital + p.cpn * coupons, fairCoupon: (1 - capital) / coupons };
}

if (typeof module !== "undefined") module.exports = { simulate, exactPrice };
