-- PostgreSQL counterpart to schema.sql. All timestamps are timezone-aware.
CREATE TABLE IF NOT EXISTS devices (
    device_id TEXT PRIMARY KEY,
    device_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS sensors (
    sensor_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES devices(device_id),
    sensor_type TEXT NOT NULL,
    unit TEXT NOT NULL,
    min_value DOUBLE PRECISION,
    max_value DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS scenarios (
    scenario_id TEXT PRIMARY KEY,
    scenario_name TEXT NOT NULL,
    generator_version TEXT NOT NULL,
    random_seed INTEGER NOT NULL,
    configuration_json TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS datasets (
    dataset_id TEXT PRIMARY KEY,
    dataset_name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS dataset_versions (
    dataset_version_id TEXT PRIMARY KEY,
    dataset_id TEXT NOT NULL REFERENCES datasets(dataset_id),
    version TEXT NOT NULL,
    sample_count BIGINT NOT NULL CHECK(sample_count >= 0),
    random_seed INTEGER,
    metadata_json TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE(dataset_id, version)
);

CREATE TABLE IF NOT EXISTS sensor_measurements (
    measurement_id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    sensor_id TEXT NOT NULL REFERENCES sensors(sensor_id),
    value DOUBLE PRECISION NOT NULL,
    sequence_number BIGINT NOT NULL,
    source_record_id TEXT NOT NULL,
    scenario_id TEXT REFERENCES scenarios(scenario_id),
    point_label SMALLINT CHECK(point_label IN (0, 1) OR point_label IS NULL),
    attack_type TEXT,
    attack_event_id TEXT
);

-- No uniqueness constraint is placed on sequence/source identity because
-- replayed measurements must remain storable as evidence for later analysis.
CREATE TABLE IF NOT EXISTS attack_events (
    attack_event_id TEXT PRIMARY KEY,
    scenario_id TEXT REFERENCES scenarios(scenario_id),
    attack_type TEXT NOT NULL,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    description TEXT,
    ground_truth_status TEXT NOT NULL DEFAULT 'known'
);

CREATE TABLE IF NOT EXISTS attack_event_sensors (
    attack_event_id TEXT NOT NULL REFERENCES attack_events(attack_event_id),
    sensor_id TEXT NOT NULL REFERENCES sensors(sensor_id),
    PRIMARY KEY (attack_event_id, sensor_id)
);

CREATE TABLE IF NOT EXISTS model_registry (
    model_id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    model_family TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS model_versions (
    model_version_id TEXT PRIMARY KEY,
    model_id TEXT NOT NULL REFERENCES model_registry(model_id),
    version TEXT NOT NULL,
    artifact_uri TEXT,
    parameters_json TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE(model_id, version)
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    dataset_version_id TEXT REFERENCES dataset_versions(dataset_version_id),
    model_version_id TEXT REFERENCES model_versions(model_version_id),
    split_strategy TEXT NOT NULL,
    random_seed INTEGER NOT NULL,
    configuration_json TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS detection_results (
    detection_id BIGSERIAL PRIMARY KEY,
    experiment_id TEXT REFERENCES experiments(experiment_id),
    sensor_id TEXT NOT NULL REFERENCES sensors(sensor_id),
    event_time TIMESTAMPTZ NOT NULL,
    anomaly_score DOUBLE PRECISION NOT NULL,
    predicted_label SMALLINT NOT NULL CHECK(predicted_label IN (0, 1)),
    predicted_attack_type TEXT,
    attack_event_id TEXT
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id BIGSERIAL PRIMARY KEY,
    detection_id BIGINT NOT NULL REFERENCES detection_results(detection_id),
    severity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL,
    acknowledged_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS system_logs (
    log_id BIGSERIAL PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL,
    level TEXT NOT NULL,
    event_type TEXT NOT NULL,
    device_id TEXT,
    request_id TEXT,
    message TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS model_monitoring_snapshots (
    monitoring_id BIGSERIAL PRIMARY KEY,
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    model_artifact_sha256 TEXT CHECK(model_artifact_sha256 IS NULL OR length(model_artifact_sha256) = 64),
    observed_at TIMESTAMPTZ NOT NULL,
    sample_count BIGINT NOT NULL CHECK(sample_count > 0),
    anomaly_rate DOUBLE PRECISION NOT NULL CHECK(anomaly_rate BETWEEN 0 AND 1),
    latency_p50_ms DOUBLE PRECISION NOT NULL CHECK(latency_p50_ms >= 0),
    latency_p95_ms DOUBLE PRECISION NOT NULL CHECK(latency_p95_ms >= latency_p50_ms),
    missing_rates_json TEXT NOT NULL,
    psi_by_feature_json TEXT NOT NULL,
    alerts_json TEXT NOT NULL,
    labelled_metrics_json TEXT,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS online_monitor_states (
    monitor_id TEXT PRIMARY KEY,
    schema_version INTEGER NOT NULL CHECK(schema_version > 0),
    revision BIGINT NOT NULL CHECK(revision > 0),
    state_json TEXT NOT NULL,
    state_sha256 CHAR(64) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_online_monitor_states_updated_at
    ON online_monitor_states(updated_at DESC);


CREATE TABLE IF NOT EXISTS online_stream_states (
    stream_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    schema_version INTEGER NOT NULL CHECK(schema_version > 0),
    revision BIGINT NOT NULL CHECK(revision > 0),
    last_sequence BIGINT NOT NULL CHECK(last_sequence >= 0),
    last_event_id TEXT NOT NULL,
    state_json TEXT NOT NULL,
    state_sha256 CHAR(64) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS online_stream_events (
    stream_id TEXT NOT NULL REFERENCES online_stream_states(stream_id) ON DELETE CASCADE,
    sequence_number BIGINT NOT NULL CHECK(sequence_number > 0),
    source_record_id TEXT NOT NULL,
    result_json TEXT NOT NULL,
    result_sha256 CHAR(64) NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (stream_id, sequence_number),
    UNIQUE (stream_id, source_record_id)
);

CREATE INDEX IF NOT EXISTS idx_online_stream_states_updated_at
    ON online_stream_states(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_online_stream_events_processed_at
    ON online_stream_events(stream_id, processed_at DESC);

CREATE TABLE IF NOT EXISTS sensor_health (
    sensor_id TEXT PRIMARY KEY REFERENCES sensors(sensor_id),
    health_score DOUBLE PRECISION CHECK(health_score BETWEEN 0 AND 1),
    status TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pg_measurements_sensor_event_time
    ON sensor_measurements(sensor_id, event_time DESC);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_received_at
    ON sensor_measurements(received_at DESC);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_source_record
    ON sensor_measurements(sensor_id, source_record_id, sequence_number);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_attack_event
    ON sensor_measurements(attack_event_id);
CREATE INDEX IF NOT EXISTS idx_pg_detections_experiment_time
    ON detection_results(experiment_id, event_time DESC);
CREATE INDEX IF NOT EXISTS idx_pg_alerts_status_created
    ON alerts(status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_pg_monitoring_model_time
    ON model_monitoring_snapshots(model_name, model_version, observed_at DESC);

CREATE INDEX IF NOT EXISTS idx_system_logs_event_time
    ON system_logs(event_type, occurred_at DESC);


CREATE TABLE IF NOT EXISTS online_event_outbox (
    outbox_id TEXT PRIMARY KEY,
    event_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'leased', 'published')),
    attempt_count BIGINT NOT NULL DEFAULT 0 CHECK(attempt_count >= 0),
    lease_owner TEXT,
    lease_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    published_at TIMESTAMPTZ,
    last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_online_event_outbox_delivery
    ON online_event_outbox(status, lease_expires_at, created_at);
),
    observed_at TIMESTAMPTZ NOT NULL,
    sample_count BIGINT NOT NULL CHECK(sample_count > 0),
    anomaly_rate DOUBLE PRECISION NOT NULL CHECK(anomaly_rate BETWEEN 0 AND 1),
    latency_p50_ms DOUBLE PRECISION NOT NULL CHECK(latency_p50_ms >= 0),
    latency_p95_ms DOUBLE PRECISION NOT NULL CHECK(latency_p95_ms >= latency_p50_ms),
    missing_rates_json TEXT NOT NULL,
    psi_by_feature_json TEXT NOT NULL,
    alerts_json TEXT NOT NULL,
    labelled_metrics_json TEXT,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS online_monitor_states (
    monitor_id TEXT PRIMARY KEY,
    schema_version INTEGER NOT NULL CHECK(schema_version > 0),
    revision BIGINT NOT NULL CHECK(revision > 0),
    state_json TEXT NOT NULL,
    state_sha256 CHAR(64) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_online_monitor_states_updated_at
    ON online_monitor_states(updated_at DESC);


CREATE TABLE IF NOT EXISTS online_stream_states (
    stream_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    schema_version INTEGER NOT NULL CHECK(schema_version > 0),
    revision BIGINT NOT NULL CHECK(revision > 0),
    last_sequence BIGINT NOT NULL CHECK(last_sequence >= 0),
    last_event_id TEXT NOT NULL,
    state_json TEXT NOT NULL,
    state_sha256 CHAR(64) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS online_stream_events (
    stream_id TEXT NOT NULL REFERENCES online_stream_states(stream_id) ON DELETE CASCADE,
    sequence_number BIGINT NOT NULL CHECK(sequence_number > 0),
    source_record_id TEXT NOT NULL,
    result_json TEXT NOT NULL,
    result_sha256 CHAR(64) NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (stream_id, sequence_number),
    UNIQUE (stream_id, source_record_id)
);

CREATE INDEX IF NOT EXISTS idx_online_stream_states_updated_at
    ON online_stream_states(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_online_stream_events_processed_at
    ON online_stream_events(stream_id, processed_at DESC);

CREATE TABLE IF NOT EXISTS sensor_health (
    sensor_id TEXT PRIMARY KEY REFERENCES sensors(sensor_id),
    health_score DOUBLE PRECISION CHECK(health_score BETWEEN 0 AND 1),
    status TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pg_measurements_sensor_event_time
    ON sensor_measurements(sensor_id, event_time DESC);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_received_at
    ON sensor_measurements(received_at DESC);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_source_record
    ON sensor_measurements(sensor_id, source_record_id, sequence_number);
CREATE INDEX IF NOT EXISTS idx_pg_measurements_attack_event
    ON sensor_measurements(attack_event_id);
CREATE INDEX IF NOT EXISTS idx_pg_detections_experiment_time
    ON detection_results(experiment_id, event_time DESC);
CREATE INDEX IF NOT EXISTS idx_pg_alerts_status_created
    ON alerts(status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_pg_monitoring_model_time
    ON model_monitoring_snapshots(model_name, model_version, observed_at DESC);

CREATE INDEX IF NOT EXISTS idx_system_logs_event_time
    ON system_logs(event_type, occurred_at DESC);


CREATE TABLE IF NOT EXISTS online_event_outbox (
    outbox_id TEXT PRIMARY KEY,
    event_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'leased', 'published')),
    attempt_count BIGINT NOT NULL DEFAULT 0 CHECK(attempt_count >= 0),
    lease_owner TEXT,
    lease_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    published_at TIMESTAMPTZ,
    last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_online_event_outbox_delivery
    ON online_event_outbox(status, lease_expires_at, created_at);
