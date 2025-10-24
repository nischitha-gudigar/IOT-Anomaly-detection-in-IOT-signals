CREATE TABLE IF NOT EXISTS enterprise (
   enterprise_id SERIAL PRIMARY KEY,
   name TEXT NOT NULL,
   description TEXT
);

CREATE TABLE IF NOT EXISTS plant (
   plant_id SERIAL PRIMARY KEY,
   enterprise_id INT REFERENCES enterprise(enterprise_id) ON DELETE CASCADE,
   name TEXT NOT NULL,
   location TEXT
);

CREATE TABLE IF NOT EXISTS line (
   line_id SERIAL PRIMARY KEY,
   plant_id INT REFERENCES plant(plant_id) ON DELETE CASCADE,
   name TEXT NOT NULL,
   description TEXT
);

CREATE TABLE IF NOT EXISTS department (
   department_id SERIAL PRIMARY KEY,
   line_id INT REFERENCES line(line_id) ON DELETE CASCADE,
   name TEXT NOT NULL,
   description TEXT
);

CREATE TABLE IF NOT EXISTS equipment (
   equipment_id SERIAL PRIMARY KEY,
   department_id INT REFERENCES department(department_id) ON DELETE CASCADE,
   name TEXT NOT NULL,
   type TEXT
);

CREATE TABLE IF NOT EXISTS sensor (
   sensor_id SERIAL PRIMARY KEY,
   equipment_id INT REFERENCES equipment(equipment_id) ON DELETE CASCADE,
   sensor_type VARCHAR(100) NOT NULL,
   model_number VARCHAR(100),
   serial_number VARCHAR(100),
   installed_date DATE,
   retired_date DATE,
   warranty_expiry DATE,
   expected_life_hrs BIGINT,
   description TEXT
);

CREATE TABLE IF NOT EXISTS sensor_property (
   property_id SERIAL PRIMARY KEY,
   sensor_id INT REFERENCES sensor(sensor_id) ON DELETE CASCADE,
   name TEXT NOT NULL,
   guid TEXT,
   unit TEXT NOT NULL,
   sp_value DOUBLE PRECISION,
   low_threshold DOUBLE PRECISION,
   high_threshold DOUBLE PRECISION,
   critical_low DOUBLE PRECISION,
   critical_high DOUBLE PRECISION,
   debounce_sec INT,
   hysteresis_percent DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS aggregated_data (
   agg_id BIGSERIAL PRIMARY KEY,
   property_id INT REFERENCES sensor_property(property_id) ON DELETE CASCADE,
   time_utc TIMESTAMP NOT NULL,
   aggregate_type TEXT NOT NULL,
   min_value DOUBLE PRECISION,
   max_value DOUBLE PRECISION,
   avg_value DOUBLE PRECISION,
   sum_value DOUBLE PRECISION,
   count_value BIGINT
);

CREATE TABLE IF NOT EXISTS anomaly_event (
    anomaly_id BIGSERIAL PRIMARY KEY,
    property_id INT REFERENCES sensor_property(property_id) ON DELETE CASCADE,
    detected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sensor_value DOUBLE PRECISION NOT NULL,
    topic TEXT,
    anomaly_type TEXT,    -- e.g. 'isolation_forest', 'threshold'
    severity TEXT,        -- e.g. 'warning', 'critical'
    extra JSONB           -- raw anomaly payload (for debugging/future)
);
