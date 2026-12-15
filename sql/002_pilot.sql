-- Pilot-specific transactional extensions.
CREATE TABLE IF NOT EXISTS supplier_purchase_order (
 run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'),
 po_id VARCHAR, material_id VARCHAR NOT NULL REFERENCES material(material_id), supplier_id VARCHAR NOT NULL REFERENCES material_supplier(supplier_id),
 ordered_qty INTEGER NOT NULL CHECK(ordered_qty>0), order_utc TIMESTAMPTZ NOT NULL,
 due_utc TIMESTAMPTZ NOT NULL CHECK(due_utc>=order_utc), received_lot_id VARCHAR,
 PRIMARY KEY(run_id,scenario_id,po_id),
 FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id),
 FOREIGN KEY(run_id,scenario_id,received_lot_id) REFERENCES material_lot(run_id,scenario_id,lot_id)
);
CREATE TABLE IF NOT EXISTS maintenance_event (
 run_id VARCHAR, scenario_id VARCHAR, source_type VARCHAR NOT NULL DEFAULT 'synthetic' CHECK(source_type='synthetic'),
 maintenance_id VARCHAR, resource_id VARCHAR NOT NULL REFERENCES resource(resource_id),
 employee_id VARCHAR NOT NULL REFERENCES employee(employee_id), kind VARCHAR NOT NULL,
 start_utc TIMESTAMPTZ NOT NULL, end_utc TIMESTAMPTZ NOT NULL CHECK(end_utc>start_utc),
 PRIMARY KEY(run_id,scenario_id,maintenance_id),
 FOREIGN KEY(run_id,scenario_id) REFERENCES run_manifest(run_id,scenario_id)
);
