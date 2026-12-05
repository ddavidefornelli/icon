"""Confronto di modelli e insiemi di feature con validazione incrociata annidata.

Ciclo esterno: 5 fold ripetuti 2 volte (10 stime per configurazione).
Ciclo interno: GridSearchCV a 3 fold sul solo training esterno sceglie gli iperparametri.
Uscite in results/: punteggi per fold, iperparametri scelti, tabella media ± dev. std.,
test t corretto (Nadeau-Bengio) del migliore contro gli altri.

Uso:  python -m ml.experiment
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, RepeatedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.features import A_NAMES, load
from ml.models import TorchMLP

RESULTS = Path(__file__).resolve().parent.parent / "results"
SEED = 0


def configs(A, C):
    """(nome, matrice X, stimatore, griglia di iperparametri)."""
    material = A[:, [A_NAMES.index("material_diff")]]
    AC = np.hstack([A, C])
    return [
        ("Baseline (media)", A, DummyRegressor(), {}),
        ("Ridge | solo materiale", material, make_pipeline(StandardScaler(), Ridge()),
         {"ridge__alpha": [1.0]}),
        ("Ridge | A dominio", A, make_pipeline(StandardScaler(), Ridge()),
         {"ridge__alpha": [0.1, 10, 1000]}),
        ("Gradient boosting | A dominio", A, HistGradientBoostingRegressor(random_state=SEED),
         {"learning_rate": [0.05, 0.1], "max_leaf_nodes": [31, 63]}),
        ("Ridge | C grezza", C, Ridge(), {"alpha": [1, 100, 1000]}),
        ("MLP | C grezza", C, TorchMLP(seed=SEED), {"hidden": [128, 512]}),
        ("MLP | A+C", AC, make_pipeline(StandardScaler(), TorchMLP(seed=SEED)),
         {"torchmlp__hidden": [128, 512]}),
    ]


def scores(y, p):
    p = np.clip(p, 0, 1)
    return {"MAE": np.abs(y - p).mean(),
            "RMSE": np.sqrt(((y - p) ** 2).mean()),
            "Accordo vantaggio": ((p > 0.5) == (y > 0.5)).mean()}


def corrected_ttest(a, b, n_train, n_test):
    """Test t con varianza corretta per CV ripetuta (Nadeau & Bengio, 2003)."""
    d = np.asarray(a) - np.asarray(b)
    k = len(d)
    t = d.mean() / np.sqrt((1 / k + n_test / n_train) * d.var(ddof=1))
    return 2 * stats.t.sf(abs(t), k - 1)


def main():
    RESULTS.mkdir(exist_ok=True)
    A, C, y = load()
    outer = RepeatedKFold(n_splits=5, n_repeats=2, random_state=SEED)
    rows, chosen = [], []
    for name, X, est, grid in configs(A, C):
        for fold, (tr, te) in enumerate(outer.split(X)):
            search = GridSearchCV(est, grid, cv=3, scoring="neg_mean_absolute_error", n_jobs=1)
            search.fit(X[tr], y[tr])
            rows.append({"modello": name, "fold": fold, **scores(y[te], search.predict(X[te]))})
            chosen.append({"modello": name, "fold": fold, **search.best_params_})
            print(name, fold, rows[-1], search.best_params_, flush=True)
    folds = pd.DataFrame(rows)
    folds.to_csv(RESULTS / "cv_folds.csv", index=False)
    pd.DataFrame(chosen).to_csv(RESULTS / "cv_params.csv", index=False)

    metrics = ["MAE", "RMSE", "Accordo vantaggio"]
    summary = folds.groupby("modello", sort=False)[metrics].agg(["mean", "std"])
    best = summary[("MAE", "mean")].idxmin()
    n_test = len(y) // 5
    pvals = {m: corrected_ttest(folds[folds.modello == best].MAE, folds[folds.modello == m].MAE,
                                len(y) - n_test, n_test)
             for m in summary.index if m != best}
    table = pd.DataFrame({m: [f"{summary.loc[i, (m, 'mean')]:.4f} ± {summary.loc[i, (m, 'std')]:.4f}"
                              for i in summary.index] for m in metrics}, index=summary.index)
    table[f"p (MAE vs {best})"] = [f"{pvals[i]:.2g}" if i in pvals else "—" for i in summary.index]
    (RESULTS / "cv_summary.md").write_text(table.to_markdown())
    print(table.to_markdown())


if __name__ == "__main__":
    main()
