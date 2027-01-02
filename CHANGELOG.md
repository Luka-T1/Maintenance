# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The ER diagram uses Chen notation with (min,max) cardinalities, a gerund, identification
  dependency and IS-A hierarchies. The table diagram is now `docs/relational-schema.mmd`.
- `work_order_parts` has a `plant_id` and references `inventory`, so only stocked parts can be
  consumed. Existing databases must be recreated.
- Only manual diagnoses can name a technician, and only corrective orders can reference a fault.
- The generator fills the inventory first, so the same random seed gives different data than 0.1.0.

## [0.1.0] - 2026-12-09

### Added

- PostgreSQL schema for plants, machines, parts, components, sensors, monthly-partitioned
  measurements, faults, diagnoses, technicians, work orders and spare-part inventory.
- Synthetic data generator with pre-fault degradation curves, telemetry outages and guaranteed
  open repairs.
- 20 analytical queries covering reliability, cost, sensor analytics and maintenance operations.
- pytest suite for the schema, seed data and every query.
- `docker-compose.yml` that starts Postgres and loads the schema and seed data.
- README with an ER diagram (Mermaid and rendered SVG) and its renderer script.
- CI running ruff and pytest against a Postgres service container.
