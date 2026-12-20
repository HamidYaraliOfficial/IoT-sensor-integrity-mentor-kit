"""Local Streamlit dashboard for offline IoT sensor integrity labs.

Run with: streamlit run dashboard/app.py
Install optional dependencies with: pip install -e ".[dashboard]".
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.detectors import METHODS, run_detector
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
