from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.mark.parametrize(
    "method",
    ["Robust Z-score","EWMA","CUSUM","IQR","Stuck-at"],
)
def test_dashboard_detector_contract_is_consistent(method):
    from dashboard.detectors import run_detector

    values=pd.Series(np.r_[np.zeros(30),np.full(12,5.0)])
    result=run_detector(method,values,threshold=3.0,window=8)
    assert list(result.columns)==["anomaly_score","predicted_alarm"]
    assert len(result)==len(values)
    assert result["predicted_alarm"].dtype==bool
    assert np.isfinite(result["anomaly_score"].to_numpy()).all()


@pytest.mark.parametrize("method",["unknown",""])
def test_dashboard_detector_rejects_unknown_method(method):
    from dashboard.detectors import run_detector

    with pytest.raises(ValueError):
        run_detector(method,[1,2,3],threshold=3.0,window=4)
