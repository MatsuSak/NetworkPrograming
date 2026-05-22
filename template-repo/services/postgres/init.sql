-- Initialize sensor_data database
CREATE TABLE IF NOT EXISTS co2_readings (
    id          SERIAL PRIMARY KEY,
    timestamp   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    co2         DOUBLE PRECISION NOT NULL,
    temperature DOUBLE PRECISION,
    humidity    DOUBLE PRECISION
);

-- Index for time-range queries
CREATE INDEX IF NOT EXISTS idx_co2_timestamp ON co2_readings (timestamp DESC);
