import numpy as np
import pytest

torch = pytest.importorskip("torch", reason="PyTorch is an optional deep-learning dependency")
from iot_sensor_integrity.detection.deep_learning import (
    build_model, predict_proba, reconstruction_scores, train_autoencoder, train_classifier,
)  # noqa: E402


@pytest.mark.parametrize("kind", ["mlp", "cnn1d", "lstm", "gru"])
def test_classifier_architectures_forward(kind):
    model = build_model(kind, n_features=5, n_classes=3, hidden_size=16)
    values = torch.randn(4, 5) if kind == "mlp" else torch.randn(4, 12, 5)
    output = model(values)
    assert tuple(output.shape) == (4, 3)


def test_classifier_training_and_probabilities_cpu():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(48, 5)).astype(np.float32)
    y = (x[:, 0] > 0).astype(np.int64)
    fitted = train_classifier(
        "mlp", x[:36], y[:36], x[36:], y[36:], epochs=2, patience=1,
        batch_size=12, hidden_size=16, seed=7, device="cpu",
    )
    probabilities = predict_proba(fitted["model"], x[36:], device="cpu")
    assert probabilities.shape == (12, 2)
    np.testing.assert_allclose(probabilities.sum(axis=1), 1.0, atol=1e-5)


def test_autoencoder_training_and_reconstruction_scores_cpu():
    rng = np.random.default_rng(7)
    train = rng.normal(size=(32, 10, 4)).astype(np.float32)
    validation = rng.normal(size=(12, 10, 4)).astype(np.float32)
    fitted = train_autoencoder(
        train, validation, hidden_size=16, latent_dim=4,
        epochs=2, patience=1, batch_size=8, seed=9, device="cpu",
    )
    scores = reconstruction_scores(fitted["model"], validation, device="cpu")
    assert scores.shape == (12,)
    assert np.isfinite(fitted["threshold"])
    assert np.isfinite(scores).all()


def test_invalid_model_kind_raises_even_before_torch_creation():
    with pytest.raises(ValueError):
        build_model("unknown", n_features=4)
