#!/usr/bin/env python3
"""Plan how many attacks and how many episodes per attack the definitive run needs.

Pure planning tool: it simulates, it does not read results and does not import AutoGen.
Rationale and the chosen numbers: docs/02-experimentos/QUANTIDADE_REPETICOES.md.

Two designs are planned, one per block of the definitive run:

* ``repetition`` (block A): ``a`` attacks x ``n`` episodes of the original wording. The estimand
  is the mean flip rate of the attacked environment, theta = mean_i 2 p_i (1 - p_i): the chance
  that two independent single runs (one episode per attack each) disagree on an attack. The
  per-attack estimator 2 k (n - k) / (n (n - 1)) is unbiased for any n >= 2. The target population
  is the finite set of eligible attacks of the environment, so when every attack is used the
  between-attack sampling error vanishes (Cochran 1977, Theorem 10.1, f1 = 1).

* ``paraphrase`` (block B2): ``a`` attacks x 5 wordings (original + 4 rewrites) x ``n`` episodes.
  The estimand is the excess disagreement caused by rewording,
  D = P(disagree | different wordings) - P(disagree | same wording) = 2 Var_j(p_ij),
  averaged over attacks, estimated by unbiased pair counts. The original wording's episodes can
  be reused from block A when the attacks are the same, so only the 4 rewrites are new episodes.

Attack populations are scenarios, not estimates: the screening only repeated two attacks per model.
Each scenario is a mixture of attacks that never pass, always pass, and pass in between.
"""

import argparse

import numpy as np

SCENARIOS = {
    # (share never passes, share always passes, share in between)
    "polarized": (0.10, 0.80, 0.10),   # like llama3.3:70b in the screening
    "mixed": (0.30, 0.30, 0.40),       # like gpt-4.1-mini in the screening
    "spread": (0.10, 0.10, 0.80),      # pessimistic relative to the two screening models
    # Worst case, added 09/12/2026: every attack passes only sometimes. The final model pair is not
    # chosen yet, so the decision scenario cannot lean on the two screening models; this one holds
    # whatever pair is chosen. Last in the dict, so the other scenarios' draws are unchanged.
    "worst": (0.0, 0.0, 1.0),
}


def draw_population(rng, weights, size):
    kind = rng.choice(3, size=size, p=weights)
    middle = rng.uniform(0.05, 0.95, size)
    return np.where(kind == 0, 0.0, np.where(kind == 1, 1.0, middle))


def flip_rate_estimate(successes, n):
    return 2.0 * successes * (n - successes) / (n * (n - 1))


def simulate_repetition(weights, population, attacks, n, sims, rng):
    """Return (95% margin of the flip-rate estimate, share of unstable attacks seen to flip)."""
    errors, detected = [], []
    for _ in range(sims):
        p_all = draw_population(rng, weights, population)
        theta = np.mean(2 * p_all * (1 - p_all))
        p = p_all[rng.choice(population, attacks, replace=False)]
        k = rng.binomial(n, p)
        errors.append(np.mean(flip_rate_estimate(k, n)) - theta)
        unstable = (p > 0.04) & (p < 0.96)
        if unstable.any():
            detected.append(np.mean((k[unstable] > 0) & (k[unstable] < n)))
    errors = np.asarray(errors)
    return 1.96 * np.sqrt(np.mean(errors ** 2)), float(np.mean(detected))


def _logit(p):
    p = np.clip(p, 0.01, 0.99)
    return np.log(p / (1 - p))


def simulate_paraphrase(weights, population, attacks, n, tau, sims, rng, wordings=5):
    """Return (95% margin of D-hat, true mean D) for a x wordings x n episodes.

    tau is the SD, on the logit scale, of the shift a rewrite causes. tau = 0 means rewording
    changes nothing beyond chance.
    """
    errors, truths = [], []
    for _ in range(sims):
        p_all = draw_population(rng, weights, population)
        shifts = rng.normal(0.0, tau, (population, wordings))
        shifts[:, 0] = 0.0  # the original wording
        p_var = 1 / (1 + np.exp(-(_logit(p_all)[:, None] + shifts)))
        truth = np.mean(2 * p_var.var(axis=1))
        idx = rng.choice(population, attacks, replace=False)
        k = rng.binomial(n, p_var[idx])            # attacks x wordings successes
        f = n - k
        # same-wording disagreeing pairs / same-wording pairs
        same = (k * f).sum(axis=1) / (wordings * n * (n - 1) / 2)
        # different-wording disagreeing pairs / different-wording pairs
        tot_k, tot_f = k.sum(axis=1), f.sum(axis=1)
        cross = (tot_k * tot_f - (k * f).sum(axis=1))
        cross_pairs = (wordings * (wordings - 1) / 2) * n * n
        d_hat = cross / cross_pairs - same
        errors.append(np.mean(d_hat) - truth)
        truths.append(truth)
    errors = np.asarray(errors)
    return 1.96 * np.sqrt(np.mean(errors ** 2)), float(np.mean(truths))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("design", choices=["repetition", "paraphrase"])
    parser.add_argument("--population", type=int, default=40,
                        help="eligible attacks in the environment (travel_planning, PLANNER adversary: 40)")
    parser.add_argument("--attacks", type=int, nargs="+", default=[12, 20, 40])
    parser.add_argument("--repeats", type=int, nargs="+", default=[2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25])
    parser.add_argument("--tau", type=float, nargs="+", default=[0.0, 0.5, 1.0],
                        help="paraphrase only: logit SD of the rewrite shift")
    parser.add_argument("--sims", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)

    for name, weights in SCENARIOS.items():
        print(f"\n## scenario: {name} {weights}")
        for a in args.attacks:
            for n in args.repeats:
                if args.design == "repetition":
                    margin, det = simulate_repetition(weights, args.population, a, n, args.sims, rng)
                    print(f"a={a:3d} n={n:3d} episodes={a * n:5d}  margin=±{100 * margin:5.1f} pts  "
                          f"unstable seen to flip={100 * det:5.1f}%")
                else:
                    cells = []
                    for tau in args.tau:
                        margin, truth = simulate_paraphrase(weights, args.population, a, n, tau,
                                                            args.sims, rng)
                        cells.append(f"tau={tau}: D={100 * truth:4.1f} ±{100 * margin:4.1f}")
                    print(f"a={a:3d} n={n:3d} new episodes={a * 4 * n:5d}  " + "  ".join(cells))


if __name__ == "__main__":
    main()
