"""Rete neurale PyTorch con interfaccia scikit-learn (per usarla nella CV annidata)."""
import numpy as np
import torch
from sklearn.base import BaseEstimator, RegressorMixin


class TorchMLP(BaseEstimator, RegressorMixin):
    """MLP feed-forward con uscita sigmoide; loss = entropia incrociata sulla probabilita'."""

    def __init__(self, hidden=256, epochs=10, lr=1e-3, weight_decay=0.0, batch=512, seed=0):
        self.hidden, self.epochs, self.lr = hidden, epochs, lr
        self.weight_decay, self.batch, self.seed = weight_decay, batch, seed

    def fit(self, X, y):
        torch.manual_seed(self.seed)
        X, y = torch.as_tensor(X, dtype=torch.float32), torch.as_tensor(y, dtype=torch.float32)
        self.net_ = torch.nn.Sequential(
            torch.nn.Linear(X.shape[1], self.hidden), torch.nn.ReLU(),
            torch.nn.Linear(self.hidden, self.hidden // 4), torch.nn.ReLU(),
            torch.nn.Linear(self.hidden // 4, 1))
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        loss_fn = torch.nn.BCEWithLogitsLoss()
        for _ in range(self.epochs):
            for idx in torch.randperm(len(X)).split(self.batch):
                opt.zero_grad()
                loss_fn(self.net_(X[idx]).squeeze(1), y[idx]).backward()
                opt.step()
        return self

    def predict(self, X):
        with torch.no_grad():
            logits = self.net_(torch.as_tensor(X, dtype=torch.float32)).squeeze(1)
        return torch.sigmoid(logits).numpy()
