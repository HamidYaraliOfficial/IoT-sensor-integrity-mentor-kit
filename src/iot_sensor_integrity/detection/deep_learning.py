"""Optional PyTorch baselines for sensor time-series classification and anomaly detection.

PyTorch is an optional dependency. Preprocessing must be fitted on training data
only; this module does not fit scalers or consume ground-truth metadata.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

import numpy as np

SUPPORTED_MODELS = {"mlp", "cnn1d", "lstm", "gru", "autoencoder"}


def _torch_modules() -> tuple[Any, Any]:
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise ImportError(
            "PyTorch is optional. Install it with pip install .[deep-learning]."
        ) from exc
    return torch, nn


def _validate_array(values: Any, *, name: str, ndim: int) -> np.ndarray:
    array = np.asarray(values, dtype=np.float32)
    if array.ndim != ndim:
        raise ValueError(f"{name} must have {ndim} dimensions")
    if array.shape[0] == 0:
        raise ValueError(f"{name} must contain at least one sample")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} contains NaN or infinite values")
    return array


def _resolve_device(torch: Any, device: str) -> Any:
    if device == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    selected = torch.device(device)
    if selected.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available")
    return selected


def build_model(
    kind: str,
    *,
    n_features: int,
    n_classes: int = 2,
    hidden_size: int = 64,
    latent_dim: int = 16,
    dropout: float = 0.2,
) -> Any:
    """Build MLP, CNN1D, LSTM, GRU or sequence autoencoder.

    MLP inputs have shape (batch, features); sequence inputs have shape
    (batch, time_steps, features). The autoencoder reconstructs its input.
    """
    if kind not in SUPPORTED_MODELS:
        raise ValueError(f"kind must be one of {sorted(SUPPORTED_MODELS)}")
    if n_features < 1 or hidden_size < 1 or latent_dim < 1:
        raise ValueError("n_features, hidden_size and latent_dim must be positive")
    if kind != "autoencoder" and n_classes < 2:
        raise ValueError("n_classes must be at least 2")
    if not 0.0 <= dropout < 1.0:
        raise ValueError("dropout must be in [0, 1)")
    torch, nn = _torch_modules()

    if kind == "mlp":
        class MLP(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                bottleneck = max(1, hidden_size // 2)
                self.network = nn.Sequential(
                    nn.Linear(n_features, hidden_size), nn.ReLU(), nn.Dropout(dropout),
                    nn.Linear(hidden_size, bottleneck), nn.ReLU(), nn.Dropout(dropout),
                    nn.Linear(bottleneck, n_classes),
                )

            def forward(self, x: Any) -> Any:
                if x.ndim != 2 or x.shape[-1] != n_features:
                    raise ValueError("MLP input must have shape (batch, n_features)")
                return self.network(x)
        return MLP()

    if kind == "cnn1d":
        class CNN1D(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                self.features = nn.Sequential(
                    nn.Conv1d(n_features, hidden_size, kernel_size=5, padding=2),
                    nn.BatchNorm1d(hidden_size), nn.ReLU(),
                    nn.Conv1d(hidden_size, hidden_size, kernel_size=3, padding=1),
                    nn.ReLU(), nn.AdaptiveAvgPool1d(1),
                )
                self.classifier = nn.Sequential(
                    nn.Flatten(), nn.Dropout(dropout), nn.Linear(hidden_size, n_classes)
                )

            def forward(self, x: Any) -> Any:
                if x.ndim != 3 or x.shape[-1] != n_features:
                    raise ValueError("CNN1D input must be (batch, time_steps, features)")
                return self.classifier(self.features(x.transpose(1, 2)))
        return CNN1D()

    if kind in {"lstm", "gru"}:
        recurrent = nn.LSTM if kind == "lstm" else nn.GRU

        class RecurrentClassifier(nn.Module):
            def __init__(self) -> None:
                super().__init__()
                self.recurrent = recurrent(
                    input_size=n_features, hidden_size=hidden_size, num_layers=2,
                    batch_first=True, dropout=dropout,
                )
                self.classifier = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden_size, n_classes))

            def forward(self, x: Any) -> Any:
                if x.ndim != 3 or x.shape[-1] != n_features:
                    raise ValueError("recurrent input must be (batch, time_steps, features)")
                sequence, _ = self.recurrent(x)
                return self.classifier(sequence[:, -1, :])
        return RecurrentClassifier()

    class SequenceAutoencoder(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Linear(n_features, hidden_size), nn.ReLU(), nn.Linear(hidden_size, latent_dim)
            )
            self.decoder = nn.Sequential(
                nn.Linear(latent_dim, hidden_size), nn.ReLU(), nn.Linear(hidden_size, n_features)
            )

        def forward(self, x: Any) -> Any:
            if x.ndim != 3 or x.shape[-1] != n_features:
                raise ValueError("autoencoder input must be (batch, time_steps, features)")
            batch, steps, features = x.shape
            flat = x.reshape(batch * steps, features)
            return self.decoder(self.encoder(flat)).reshape(batch, steps, features)
    return SequenceAutoencoder()


def train_classifier(
    kind: str,
    x_train: Any,
    y_train: Any,
    x_validation: Any,
    y_validation: Any,
    *,
    n_classes: int | None = None,
    hidden_size: int = 64,
    dropout: float = 0.2,
    epochs: int = 50,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    weight_decay: float = 1e-4,
    patience: int = 7,
    seed: int = 42,
    device: str = "auto",
) -> dict[str, Any]:
    """Train a classifier with validation-based early stopping.

    No test data is accepted: choose the model on train/validation only, then
    evaluate once on an independent holdout.
    """
    if kind == "autoencoder":
        raise ValueError("use train_autoencoder for reconstruction models")
    if kind not in SUPPORTED_MODELS:
        raise ValueError(f"kind must be one of {sorted(SUPPORTED_MODELS - {'autoencoder'})}")
    if epochs < 1 or batch_size < 1 or patience < 1 or learning_rate <= 0:
        raise ValueError("epochs, batch_size, patience and learning_rate must be positive")
    xtr = _validate_array(x_train, name="x_train", ndim=2 if kind == "mlp" else 3)
    xval = _validate_array(x_validation, name="x_validation", ndim=2 if kind == "mlp" else 3)
    ytr = np.asarray(y_train)
    yval = np.asarray(y_validation)
    if ytr.ndim != 1 or ytr.shape[0] != xtr.shape[0]:
        raise ValueError("y_train must be one-dimensional and aligned with x_train")
    if yval.ndim != 1 or yval.shape[0] != xval.shape[0]:
        raise ValueError("y_validation must be one-dimensional and aligned with x_validation")
    if not np.issubdtype(ytr.dtype, np.integer) or not np.issubdtype(yval.dtype, np.integer):
        raise ValueError("class labels must be integer encoded")
    ytr = ytr.astype(np.int64)
    yval = yval.astype(np.int64)

    torch, nn = _torch_modules()
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    selected_device = _resolve_device(torch, device)
    inferred_classes = int(max(ytr.max(initial=0), yval.max(initial=0)) + 1)
    classes = inferred_classes if n_classes is None else int(n_classes)
    if classes < 2 or np.any(ytr < 0) or np.any(yval < 0) or np.any(ytr >= classes) or np.any(yval >= classes):
        raise ValueError("class labels must be integers in [0, n_classes)")
    model = build_model(
        kind, n_features=xtr.shape[-1], n_classes=classes,
        hidden_size=hidden_size, dropout=dropout,
    ).to(selected_device)
    train_ds = torch.utils.data.TensorDataset(torch.from_numpy(xtr), torch.from_numpy(ytr))
    val_x = torch.from_numpy(xval).to(selected_device)
    val_y = torch.from_numpy(yval).to(selected_device)
    generator = torch.Generator().manual_seed(seed)
    loader = torch.utils.data.DataLoader(
        train_ds, batch_size=batch_size, shuffle=True, generator=generator
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=weight_decay)
    loss_fn = nn.CrossEntropyLoss()
    best_state = deepcopy(model.state_dict())
    best_loss = float("inf")
    best_epoch = 0
    wait = 0
    history: list[dict[str, float]] = []
    for epoch in range(1, epochs + 1):
        model.train()
        train_losses = []
        for batch_x, batch_y in loader:
            batch_x = batch_x.to(selected_device)
            batch_y = batch_y.to(selected_device)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(batch_x), batch_y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            train_losses.append(float(loss.detach().cpu()))
        model.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(model(val_x), val_y).cpu())
        train_loss = float(np.mean(train_losses))
        history.append({"epoch": float(epoch), "train_loss": train_loss, "validation_loss": val_loss})
        if val_loss < best_loss - 1e-8:
            best_loss = val_loss
            best_epoch = epoch
            best_state = deepcopy(model.state_dict())
            wait = 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best_state)
    model.eval()
    return {
        "model": model, "history": history, "best_epoch": best_epoch,
        "best_validation_loss": best_loss, "device": str(selected_device), "seed": seed,
    }


def predict_proba(
    model: Any, values: Any, *, batch_size: int = 256, device: str = "auto"
) -> np.ndarray:
    """Return softmax class probabilities for an already-trained classifier."""
    torch, _ = _torch_modules()
    array = np.asarray(values, dtype=np.float32)
    if array.ndim not in {2, 3} or array.shape[0] == 0 or not np.isfinite(array).all():
        raise ValueError("values must be a non-empty finite 2D or 3D array")
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    selected_device = _resolve_device(torch, device)
    model = model.to(selected_device)
    model.eval()
    outputs = []
    with torch.no_grad():
        for start in range(0, array.shape[0], batch_size):
            batch = torch.from_numpy(array[start : start + batch_size]).to(selected_device)
            outputs.append(torch.softmax(model(batch), dim=1).cpu().numpy())
    return np.concatenate(outputs, axis=0)


def train_autoencoder(
    x_train_normal: Any,
    x_validation_normal: Any,
    *,
    hidden_size: int = 64,
    latent_dim: int = 16,
    epochs: int = 50,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
    patience: int = 7,
    threshold_quantile: float = 0.99,
    seed: int = 42,
    device: str = "auto",
) -> dict[str, Any]:
    """Train on clean windows only; threshold is calibrated on clean validation windows."""
    if epochs < 1 or batch_size < 1 or patience < 1 or learning_rate <= 0:
        raise ValueError("epochs, batch_size, patience and learning_rate must be positive")
    if not 0.5 < threshold_quantile < 1.0:
        raise ValueError("threshold_quantile must be in (0.5, 1.0)")
    xtr = _validate_array(x_train_normal, name="x_train_normal", ndim=3)
    xval = _validate_array(x_validation_normal, name="x_validation_normal", ndim=3)
    if xtr.shape[-1] != xval.shape[-1]:
        raise ValueError("train and validation feature counts must match")
    torch, nn = _torch_modules()
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    selected_device = _resolve_device(torch, device)
    model = build_model(
        "autoencoder", n_features=xtr.shape[-1],
        hidden_size=hidden_size, latent_dim=latent_dim,
    ).to(selected_device)
    dataset = torch.utils.data.TensorDataset(torch.from_numpy(xtr))
    generator = torch.Generator().manual_seed(seed)
    loader = torch.utils.data.DataLoader(
        dataset, batch_size=batch_size, shuffle=True, generator=generator
    )
    val_tensor = torch.from_numpy(xval).to(selected_device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    loss_fn = nn.MSELoss()
    best_state = deepcopy(model.state_dict())
    best_loss = float("inf")
    best_epoch = 0
    wait = 0
    history: list[dict[str, float]] = []
    for epoch in range(1, epochs + 1):
        model.train()
        losses = []
        for (batch,) in loader:
            batch = batch.to(selected_device)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(batch), batch)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            losses.append(float(loss.detach().cpu()))
        model.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(model(val_tensor), val_tensor).cpu())
        train_loss = float(np.mean(losses))
        history.append({"epoch": float(epoch), "train_loss": train_loss, "validation_loss": val_loss})
        if val_loss < best_loss - 1e-8:
            best_loss = val_loss
            best_epoch = epoch
            best_state = deepcopy(model.state_dict())
            wait = 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best_state)
    model.eval()
    scores = reconstruction_scores(model, xval, device=str(selected_device))
    threshold = float(np.quantile(scores, threshold_quantile))
    return {
        "model": model, "history": history, "best_epoch": best_epoch,
        "best_validation_loss": best_loss, "threshold": threshold,
        "threshold_quantile": threshold_quantile, "device": str(selected_device), "seed": seed,
    }


def reconstruction_scores(
    model: Any, values: Any, *, batch_size: int = 256, device: str = "auto"
) -> np.ndarray:
    """Return per-window mean squared reconstruction error."""
    torch, _ = _torch_modules()
    array = _validate_array(values, name="values", ndim=3)
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    selected_device = _resolve_device(torch, device)
    model = model.to(selected_device)
    model.eval()
    scores = []
    with torch.no_grad():
        for start in range(0, array.shape[0], batch_size):
            batch = torch.from_numpy(array[start : start + batch_size]).to(selected_device)
            error = torch.mean((model(batch) - batch) ** 2, dim=(1, 2))
            scores.append(error.cpu().numpy())
    return np.concatenate(scores, axis=0)
