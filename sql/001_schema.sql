-- FactoryIQ v0.2 initial DuckDB schema. One immutable master-data snapshot per database; facts scoped to run/scenario.
-- Cross-row chronology, state, conservation, and SKU consistency require validation queries in later stages.
CREATE TABLE IF NOT EXISTS material_supplier (
  supplier_id VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, lead_days INTEGER NOT NULL CHECK(lead_days>=0), currency VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS product (
  sku VARCHAR PRIMARY KEY, family VARCHAR NOT NULL, variant VARCHAR NOT NULL, ghost_sku VARCHAR UNIQUE
);

CREATE TABLE IF NOT EXISTS material (
  material_id VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, supplier_id VARCHAR NOT NULL REFERENCES material_supplier(supplier_id), uom VARCHAR NOT NULL, standard_cost_cents BIGINT NOT NULL CHECK(standard_cost_cents>=0)
);

CREATE TABLE IF NOT EXISTS bom (
  sku VARCHAR REFERENCES product(sku), revision VARCHAR, material_id VARCHAR REFERENCES material(material_id), quantity DECIMAL(18,4) NOT NULL CHECK(quantity>0), uom VARCHAR NOT NULL, issue_stage VARCHAR NOT NULL, effective_date DATE NOT NULL, PRIMARY KEY(sku,revision,material_id)
);

CREATE TABLE IF NOT EXISTS work_center (
  station_id VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, resource_count INTEGER NOT NULL CHECK(resource_count>0)
);

CREATE TABLE IF NOT EXISTS resource (
  resource_id VARCHAR PRIMARY KEY, station_id VARCHAR NOT NULL REFERENCES work_center(station_id), asset_class VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS routing (
  family VARCHAR, revision VARCHAR, sequence INTEGER CHECK(sequence>0), station_id VARCHAR NOT NULL REFERENCES work_center(station_id), standard_minutes DECIMAL(10,2) NOT NULL CHECK(standard_minutes>0), PRIMARY KEY(family,revision,sequence)
);

CREATE TABLE IF NOT EXISTS employee (
  employee_id VARCHAR PRIMARY KEY, role VARCHAR NOT NULL, resource_id VARCHAR REFERENCES resource(resource_id), shift_id VARCHAR NOT NULL, hourly_rate_cents BIGINT NOT NULL CHECK(hourly_rate_cents>=0)
);

CREATE TABLE IF NOT EXISTS customer (
  customer_id VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, channel VARCHAR NOT NULL, active_in_pilot BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS run_manifest (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL CHECK(source_type='synthetic'), seed BIGINT NOT NULL, config_hash VARCHAR NOT NULL, schema_version VARCHAR NOT NULL, start_date DATE NOT NULL, end_date DATE NOT NULL CHECK(end_date>=start_date), PRIMARY KEY(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS shift_calendar (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), local_date DATE, shift_id VARCHAR, start_utc TIMESTAMPTZ NOT NULL, end_utc TIMESTAMPTZ NOT NULL CHECK(end_utc>start_utc), planned_minutes INTEGER NOT NULL CHECK(planned_minutes>=0), PRIMARY KEY(run_id,scenario_id,local_date,shift_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS customer_order_line (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), order_id VARCHAR, line_id VARCHAR, customer_id VARCHAR NOT NULL REFERENCES customer(customer_id), sku VARCHAR NOT NULL REFERENCES product(sku), ordered_qty INTEGER NOT NULL CHECK(ordered_qty>0), order_utc TIMESTAMPTZ NOT NULL, due_utc TIMESTAMPTZ NOT NULL CHECK(due_utc>=order_utc), unit_price_cents BIGINT NOT NULL CHECK(unit_price_cents>=0), PRIMARY KEY(run_id,scenario_id,order_id,line_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS work_order (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), work_order_id VARCHAR, sku VARCHAR NOT NULL REFERENCES product(sku), bom_revision VARCHAR NOT NULL, routing_revision VARCHAR NOT NULL, planned_units INTEGER NOT NULL CHECK(planned_units>0), release_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,work_order_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS unit (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), serial_id VARCHAR, work_order_id VARCHAR NOT NULL, sku VARCHAR NOT NULL REFERENCES product(sku), disposition VARCHAR NOT NULL, PRIMARY KEY(run_id,scenario_id,serial_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,work_order_id) REFERENCES work_order(run_id,scenario_id,work_order_id)
);

CREATE TABLE IF NOT EXISTS production_event (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), event_id VARCHAR, serial_id VARCHAR NOT NULL, station_id VARCHAR NOT NULL REFERENCES work_center(station_id), resource_id VARCHAR NOT NULL REFERENCES resource(resource_id), employee_id VARCHAR NOT NULL REFERENCES employee(employee_id), start_utc TIMESTAMPTZ NOT NULL, end_utc TIMESTAMPTZ NOT NULL CHECK(end_utc>start_utc), result VARCHAR NOT NULL, attempt INTEGER NOT NULL CHECK(attempt>0), PRIMARY KEY(run_id,scenario_id,event_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);

CREATE TABLE IF NOT EXISTS resource_state_event (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), event_id VARCHAR, resource_id VARCHAR NOT NULL REFERENCES resource(resource_id), start_utc TIMESTAMPTZ NOT NULL, end_utc TIMESTAMPTZ NOT NULL CHECK(end_utc>start_utc), state VARCHAR NOT NULL, reason VARCHAR, PRIMARY KEY(run_id,scenario_id,event_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS material_lot (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), lot_id VARCHAR, material_id VARCHAR NOT NULL REFERENCES material(material_id), received_qty DECIMAL(18,4) NOT NULL CHECK(received_qty>0), received_utc TIMESTAMPTZ NOT NULL, unit_cost_cents BIGINT NOT NULL CHECK(unit_cost_cents>=0), PRIMARY KEY(run_id,scenario_id,lot_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS material_movement (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), movement_id VARCHAR, lot_id VARCHAR NOT NULL, quantity DECIMAL(18,4) NOT NULL CHECK(quantity>0), from_state VARCHAR NOT NULL, to_state VARCHAR NOT NULL CHECK(to_state<>from_state), work_order_id VARCHAR, serial_id VARCHAR, event_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,movement_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,lot_id) REFERENCES material_lot(run_id,scenario_id,lot_id), FOREIGN KEY(run_id,scenario_id,work_order_id) REFERENCES work_order(run_id,scenario_id,work_order_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);

CREATE TABLE IF NOT EXISTS quality_event (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), inspection_id VARCHAR, serial_id VARCHAR NOT NULL, station_id VARCHAR NOT NULL REFERENCES work_center(station_id), attempt INTEGER NOT NULL CHECK(attempt>0), result VARCHAR NOT NULL, defect_code VARCHAR, event_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,inspection_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);

CREATE TABLE IF NOT EXISTS finished_goods_movement (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), movement_id VARCHAR, serial_id VARCHAR NOT NULL, from_state VARCHAR NOT NULL, to_state VARCHAR NOT NULL CHECK(to_state<>from_state), event_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,movement_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);

CREATE TABLE IF NOT EXISTS shipment_line (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), shipment_id VARCHAR, line_id VARCHAR, order_id VARCHAR NOT NULL, order_line_id VARCHAR NOT NULL, sku VARCHAR NOT NULL REFERENCES product(sku), shipped_qty INTEGER NOT NULL CHECK(shipped_qty>0), dispatch_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,shipment_id,line_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,order_id,order_line_id) REFERENCES customer_order_line(run_id,scenario_id,order_id,line_id)
);

CREATE TABLE IF NOT EXISTS shipment_serial (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), shipment_id VARCHAR, line_id VARCHAR, serial_id VARCHAR, UNIQUE(run_id,scenario_id,serial_id), PRIMARY KEY(run_id,scenario_id,shipment_id,line_id,serial_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,shipment_id,line_id) REFERENCES shipment_line(run_id,scenario_id,shipment_id,line_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);

CREATE TABLE IF NOT EXISTS receipt_ack (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), receipt_id VARCHAR, line_id VARCHAR, shipment_id VARCHAR NOT NULL, shipment_line_id VARCHAR NOT NULL, accepted_qty INTEGER NOT NULL CHECK(accepted_qty>=0), rejected_qty INTEGER NOT NULL CHECK(rejected_qty>=0), receipt_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,receipt_id,line_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,shipment_id,shipment_line_id) REFERENCES shipment_line(run_id,scenario_id,shipment_id,line_id)
);

CREATE TABLE IF NOT EXISTS telemetry (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), resource_id VARCHAR REFERENCES resource(resource_id), event_utc TIMESTAMPTZ, sensor VARCHAR, value DOUBLE NOT NULL, uom VARCHAR NOT NULL, operating_condition VARCHAR NOT NULL, PRIMARY KEY(run_id,scenario_id,resource_id,event_utc,sensor), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);

CREATE TABLE IF NOT EXISTS cost_event (
  run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'), cost_event_id VARCHAR, work_order_id VARCHAR, serial_id VARCHAR, cost_type VARCHAR NOT NULL, amount_cents BIGINT NOT NULL CHECK(amount_cents>=0), event_utc TIMESTAMPTZ NOT NULL, PRIMARY KEY(run_id,scenario_id,cost_event_id), FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id), FOREIGN KEY(run_id,scenario_id,work_order_id) REFERENCES work_order(run_id,scenario_id,work_order_id), FOREIGN KEY(run_id,scenario_id,serial_id) REFERENCES unit(run_id,scenario_id,serial_id)
);
