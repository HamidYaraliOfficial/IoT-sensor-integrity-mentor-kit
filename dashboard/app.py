"""Local Streamlit dashboard for offline IoT sensor integrity labs.

Run with: streamlit run dashboard/app.py
Install optional dependencies with: pip install -e ".[dashboard]".
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.detectors import METHODS, run_detector
from dashboard.monitoring import (
    load_monitoring_history,
    load_trust_calibration_history,
    monitoring_history_frame,
    trust_calibration_history_frame,
)
from iot_sensor_integrity.simulation.dataset_builder import build_synthetic_dataset


def _sample_frame() -> pd.DataFrame:
    data, _ = build_synthetic_dataset(samples_per_sensor=1000, seed=42, level=2)
    return data


def _read_uploaded(file) -> pd.DataFrame:
    frame = pd.read_csv(file)
    required = {"sensor_id", "value"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"CSV is missing columns: {', '.join(sorted(missing))}")
    if "received_at" in frame.columns:
        frame["received_at"] = pd.to_datetime(frame["received_at"], utc=True, errors="coerce")
        sort_column = "received_at"
    elif "event_time" in frame.columns:
        frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="coerce")
        sort_column = "event_time"
    else:
        frame["_row_order"] = range(len(frame))
        sort_column = "_row_order"
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame.dropna(subset=["sensor_id", "value", sort_column])
    return frame.sort_values(["sensor_id", sort_column]).reset_index(drop=True)


def _render_monitoring_history() -> None:
    st.title("تاریخچه پایش و کیفیت مدل")
    st.caption(
        "نمای فقط‌خواندنی از Snapshotهای ذخیره‌شده؛ این صفحه مدل را دوباره اجرا نمی‌کند."
    )
    backend = st.radio(
        "منبع داده پایش",
        ["SQLite محلی", "PostgreSQL"],
        horizontal=True,
    )
    limit = st.slider("تعداد Snapshot", min_value=1, max_value=1000, value=100, step=1)
    model_name = st.text_input("نام مدل (اختیاری)")
    model_version = st.text_input("نسخه مدل (اختیاری)")
    normalized_name = model_name.strip() or None
    normalized_version = model_version.strip() or None
    if (normalized_name is None) != (normalized_version is None):
        st.info("برای فیلتر، نام مدل و نسخه را هر دو وارد کنید؛ در غیر این صورت هر دو را خالی بگذارید.")
        return

    try:
        if backend == "SQLite محلی":
            default_path = os.getenv(
                "IOT_SQLITE_PATH",
                "data/model-monitoring.sqlite3",
            )
            sqlite_path = st.text_input("مسیر فایل SQLite", value=default_path)
            reports = load_monitoring_history(
                sqlite_path=Path(sqlite_path).expanduser(),
                limit=limit,
                model_name=normalized_name,
                model_version=normalized_version,
            )
        else:
            postgres_url = os.getenv("IOT_POSTGRES_URL", "").strip()
            if not postgres_url:
                st.info(
                    "برای PostgreSQL، متغیر محیطی IOT_POSTGRES_URL را با Runtime Role تنظیم کنید."
                )
                return
            reports = load_monitoring_history(
                postgres_url=postgres_url,
                limit=limit,
                model_name=normalized_name,
                model_version=normalized_version,
            )
    except FileNotFoundError:
        st.info(
            "فایل پایگاه داده پیدا نشد. ابتدا یک Snapshot با "
            "iot-integrity-model-monitor ذخیره کنید و مسیر SQLite را وارد کنید."
        )
        return
    except Exception as exc:  # noqa: BLE001 - do not expose connection details
        st.error(f"خواندن تاریخچه ناموفق بود؛ نوع خطا: {type(exc).__name__}")
        return

    frame = monitoring_history_frame(reports)
    if frame.empty:
        st.info("برای فیلتر و پایگاه داده انتخاب‌شده Snapshotی ثبت نشده است.")
        return

    metric_columns = st.columns(3)
    metric_columns[0].metric("تعداد Snapshot", f"{len(frame):,}")
    metric_columns[1].metric("نسخه‌های مدل", f"{frame[['model_name', 'model_version']].drop_duplicates().shape[0]:,}")
    metric_columns[2].metric("هشدارهای ثبت‌شده", f"{int(frame['alert_count'].sum()):,}")

    st.subheader("روند پنجره‌های ارزیابی")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    if normalized_name is not None:
        trend = frame.sort_values("observed_at").set_index("observed_at")
        st.line_chart(
            trend[["anomaly_rate", "latency_p95_ms"]],
            use_container_width=True,
        )
    else:
        st.caption("برای مشاهده نمودار روند یک مدل، نام و نسخه آن را در فیلتر وارد کنید.")

    options = list(range(len(reports)))
    selected = st.selectbox(
        "جزئیات Snapshot",
        options=options,
        format_func=lambda index: (
            f"{reports[index]['model_name']}@{reports[index]['model_version']} — "
            f"{reports[index]['observed_at']}"
        ),
    )
    st.json(reports[selected])
    st.warning(
        "PSI و نرخ خروجی مثبت شاخص پایش توزیع/پیش‌بینی هستند و به‌تنهایی اثبات حمله یا افت کیفیت برون‌نمونه نیستند."
    )


def _render_trust_calibration_history() -> None:
    st.title("تاریخچه کالیبراسیون و اعتماد حسگر")
    st.caption(
        "نمای فقط‌خواندنی پنجره‌های ارزیابی Labelدار؛ Label فقط برای محاسبه Metricهای پس از پیش‌بینی مصرف شده است."
    )
    backend = st.radio(
        "منبع داده Calibration",
        ["SQLite محلی", "PostgreSQL"],
        horizontal=True,
        key="trust_calibration_backend",
    )
    limit = st.slider(
        "تعداد پنجره‌ها",
        min_value=1,
        max_value=1000,
        value=100,
        step=1,
        key="trust_calibration_limit",
    )
    model_name = st.text_input("نام Policy/مدل", key="trust_calibration_model")
    model_version = st.text_input("نسخه Policy", key="trust_calibration_version")
    normalized_name = model_name.strip() or None
    normalized_version = model_version.strip() or None
    if (normalized_name is None) != (normalized_version is None):
        st.info("برای فیلتر، نام Policy و نسخه را هر دو وارد کنید؛ یا هر دو را خالی بگذارید.")
        return

    try:
        if backend == "SQLite محلی":
            default_path = os.getenv(
                "IOT_SQLITE_PATH",
                "data/model-monitoring.sqlite3",
            )
            sqlite_path = st.text_input(
                "مسیر فایل SQLite",
                value=default_path,
                key="trust_calibration_sqlite_path",
            )
            reports = load_trust_calibration_history(
                sqlite_path=Path(sqlite_path).expanduser(),
                limit=limit,
                model_name=normalized_name,
                model_version=normalized_version,
            )
        else:
            postgres_url = os.getenv("IOT_POSTGRES_URL", "").strip()
            if not postgres_url:
                st.info(
                    "برای PostgreSQL، متغیر محیطی IOT_POSTGRES_URL را با Runtime Role تنظیم کنید."
                )
                return
            reports = load_trust_calibration_history(
                postgres_url=postgres_url,
                limit=limit,
                model_name=normalized_name,
                model_version=normalized_version,
            )
    except FileNotFoundError:
        st.info("فایل پایگاه داده پیدا نشد؛ مسیر SQLite را بررسی کنید.")
        return
    except Exception as exc:  # noqa: BLE001 - do not expose connection details
        st.error(f"خواندن تاریخچه Calibration ناموفق بود؛ نوع خطا: {type(exc).__name__}")
        return

    frame = trust_calibration_history_frame(reports)
    if frame.empty:
        st.info("برای فیلتر و پایگاه داده انتخاب‌شده پنجرهٔ Calibration ثبت نشده است.")
        return

    metrics = st.columns(4)
    metrics[0].metric("تعداد پنجره‌ها", f"{len(frame):,}")
    metrics[1].metric("هشدارها", f"{int(frame['alert_count'].sum()):,}")
    metrics[2].metric("نسخه‌های Policy", f"{frame[['model_name', 'model_version']].drop_duplicates().shape[0]:,}")
    metrics[3].metric(
        "پنجره‌های ناکافی",
        f"{int(frame['status'].eq('insufficient_samples').sum()):,}",
    )

    st.subheader("روند کیفیت کالیبراسیون")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    if normalized_name is not None:
        trend = frame.sort_values("observed_at").set_index("observed_at")
        available = [
            column
            for column in (
                "brier_score",
                "log_loss",
                "expected_calibration_error",
                "false_accept_rate",
                "trusted_recall",
            )
            if trend[column].notna().any()
        ]
        if available:
            st.line_chart(trend[available], use_container_width=True)

    options = list(range(len(reports)))
    selected = st.selectbox(
        "جزئیات پنجره Calibration",
        options=options,
        format_func=lambda index: (
            f"{reports[index]['model_name']}@{reports[index]['model_version']} — "
            f"{reports[index]['window_id']} — {reports[index]['status']}"
        ),
        key="trust_calibration_selected",
    )
    report = reports[selected]
    st.json(report)
    st.caption(
        "SHA-256 و Fingerprintها شناسایی نسخه و داده را در Registry ثبت می‌کنند؛ امضای دیجیتال یا اثبات منشأ مستقل نیستند."
    )
    st.warning(
        "هشدار افت Calibration/Operating Point اثبات حمله نیست. نتیجه فقط نسبت به Label عملیاتی تأییدشده معنا دارد؛ پنجرهٔ ناکافی، وضعیت سالم محسوب نمی‌شود."
    )


def main() -> None:
    st.set_page_config(page_title="IoT Sensor Integrity Lab", page_icon="🛡️", layout="wide")
    st.markdown(
        """
        <style>
        html, body, [class*="css"] { direction: rtl; text-align: right; }
        section[data-testid="stSidebar"] { direction: rtl; }
        div[data-testid="stMetric"] { text-align: right; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    page = st.sidebar.radio(
        "بخش داشبورد",
        ["آزمایشگاه آفلاین", "تاریخچه پایش مدل", "تاریخچه Calibration Trust"],
    )
    if page == "تاریخچه پایش مدل":
        _render_monitoring_history()
        return
    if page == "تاریخچه Calibration Trust":
        _render_trust_calibration_history()
        return
    st.title("آزمایشگاه یکپارچگی داده حسگرهای IoT")
    st.caption("محیط آفلاین آموزشی برای مشاهده داده، آزمایش detectorهای آماری و تحلیل هشدارها")

    left, right = st.columns([1, 2])
    with left:
        uploaded = st.file_uploader("بارگذاری CSV حسگر", type=["csv"])
        use_sample = st.checkbox("استفاده از داده مصنوعی نمونه", value=uploaded is None)
        method = st.selectbox("روش تشخیص", METHODS)
        threshold = st.slider("آستانه / ضریب حساسیت",1.0,8.0,3.5,0.1)
        window = st.slider("طول پنجره",4,48,12)
        run = st.button("اجرای تشخیص",type="primary",use_container_width=True)

    try:
        if uploaded is not None:
            data=_read_uploaded(uploaded)
            origin="فایل CSV بارگذاری‌شده"
        elif use_sample:
            data=_sample_frame()
            origin="داده مصنوعی آموزشی (Seed=42)"
        else:
            st.info("یک فایل CSV بارگذاری کنید یا داده نمونه را فعال نگه دارید.")
            return
    except Exception as exc:
        st.error(f"خواندن داده با خطا روبه‌رو شد: {exc}")
        return
    if data.empty:
        st.warning("پس از اعتبارسنجی، رکورد قابل استفاده‌ای باقی نماند.")
        return

    sensors=sorted(data["sensor_id"].astype(str).unique())
    selected_sensor=st.selectbox("حسگر",sensors)
    sensor_data=data.loc[data["sensor_id"].astype(str).eq(selected_sensor)].copy()
    time_column="received_at" if "received_at" in sensor_data.columns else (
        "event_time" if "event_time" in sensor_data.columns else "_row_order"
    )
    sensor_data=sensor_data.sort_values(time_column).reset_index(drop=True)

    with right:
        m1,m2,m3=st.columns(3)
        m1.metric("تعداد رکوردها",f"{len(data):,}")
        m2.metric("تعداد حسگرها",f"{len(sensors):,}")
        m3.metric("منبع داده",origin)
        st.subheader("نمای کلی داده")
        st.dataframe(sensor_data.head(20),use_container_width=True,hide_index=True)

    if run:
        try:
            output=run_detector(method,sensor_data["value"],threshold=threshold,window=window)
        except Exception as exc:
            st.error(f"اجرای detector ناموفق بود: {exc}")
            return
        sensor_data["anomaly_score"]=output["anomaly_score"].to_numpy()
        sensor_data["predicted_alarm"]=output["predicted_alarm"].to_numpy()
        alert_count=int(output["predicted_alarm"].sum())
        normal_count=int(len(output)-alert_count)
        c1,c2,c3=st.columns(3)
        c1.metric("هشدارها",f"{alert_count:,}")
        c2.metric("نمونه‌های بدون هشدار",f"{normal_count:,}")
        c3.metric("نرخ هشدار",f"{alert_count/len(output):.2%}")
        st.subheader("سری زمانی و امتیاز تشخیص")
        st.line_chart(sensor_data.set_index(time_column)[["value","anomaly_score"]],use_container_width=True)
        st.subheader("نمونه‌های علامت‌گذاری‌شده")
        st.dataframe(sensor_data.loc[sensor_data["predicted_alarm"]],use_container_width=True,hide_index=True)
        st.download_button(
            "دریافت خروجی تشخیص CSV",
            data=sensor_data.to_csv(index=False).encode("utf-8-sig"),
            file_name="sensor_detection_results.csv",
            mime="text/csv",
        )
        if "label" in sensor_data.columns:
            st.info("ستون label فقط برای تحلیل پس از تشخیص است؛ detector آن را به‌عنوان ورودی مصرف نمی‌کند.")
    else:
        st.info("روش و پارامترها را انتخاب کنید و «اجرای تشخیص» را بزنید.")
    st.warning("این داشبورد آموزشی و آفلاین است؛ اعداد داده مصنوعی نتیجه صنعتی یا benchmark میدانی نیستند.")


if __name__ == "__main__":
    main()
