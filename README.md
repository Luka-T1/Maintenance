# Maintenance

An ER model and PostgreSQL schema for a factory of self-healing machines, with a synthetic data generator that produces degradation-before-failure signals and 20 analytical SQL queries.

[![CI](https://github.com/Luka-T1/Maintenance/actions/workflows/ci.yml/badge.svg)](https://github.com/Luka-T1/Maintenance/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![PostgreSQL 14+](https://img.shields.io/badge/PostgreSQL-14%2B-336791)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Version](https://img.shields.io/badge/version-v0.1.0-informational)

## ER model

![ER diagram](docs/assets/er-diagram.svg)

Chen notation with (min,max) cardinalities. A cardinality stands next to the type it restricts: a machine is
hosted by exactly one plant (1,1), and a plant hosts any number of machines (0,N).

| Concept | Drawn as | In this model |
| --- | --- | --- |
| Entity type | rectangle | PLANT, MACHINE, PART, SENSOR, FAULT, ... |
| Relationship type | diamond | HOSTS, SUFFERS, MONITORS, ... |
| Gerund | diamond inside a rectangle | STOCKS links PLANT and PART, and takes part in CONSUMES as an entity. A work order can only use a part that some plant stocks. |
| Identification dependency | thick diamond and rectangle | COMPONENT is identified by its machine, position and installation time; MEASUREMENT by its sensor and time. |
| IS-A hierarchy | IS-A diamond above thick rectangles | Only a CORRECTIVE work order repairs a fault. Only a MANUAL diagnosis is made by a technician. |

The diagram shows identifiers (underlined) and the attributes of STOCKS and CONSUMES; `schema.sql` has the rest.
One rule does not fit the notation and is not enforced by the schema either: a component named by a fault or
a sensor should belong to the same machine as that fault or sensor.

`python docs/render_er.py` draws the SVG, and `tests/test_er_model.py` checks the model against the schema.

<details>
<summary>Relational schema (tables and foreign keys)</summary>

```mermaid
erDiagram
    PLANTS ||--o{ MACHINES : hosts
    PLANTS ||--o{ TECHNICIANS : employs
    PLANTS ||--o{ INVENTORY : stocks
    PARTS ||--o{ INVENTORY : "stocked as"
    MACHINES ||--o{ COMPONENTS : "is built from"
    PARTS ||--o{ COMPONENTS : "defines"
    MACHINES ||--o{ SENSORS : carries
    COMPONENTS |o--o{ SENSORS : monitors
    SENSOR_TYPES ||--o{ SENSORS : classifies
    SENSORS ||--o{ MEASUREMENTS : "records (monthly partitions)"
    MACHINES ||--o{ FAULTS : suffers
    COMPONENTS |o--o{ FAULTS : "affected by"
    FAULT_CAUSES |o--o{ FAULTS : "confirmed root cause"
    FAULTS ||--o{ DIAGNOSES : "is diagnosed by"
    FAULT_CAUSES ||--o{ DIAGNOSES : "suspected cause"
    TECHNICIANS |o--o{ DIAGNOSES : makes
    FAULTS |o--o{ WORK_ORDERS : "is repaired by"
    MACHINES ||--o{ WORK_ORDERS : "is serviced by"
    TECHNICIANS |o--o{ WORK_ORDERS : "is assigned"
    WORK_ORDERS ||--o{ WORK_ORDER_PARTS : consumes
    INVENTORY ||--o{ WORK_ORDER_PARTS : "is issued to"

    PLANTS {
        int plant_id PK
        text code UK
        text name
        char2 country
    }
    MACHINES {
        int machine_id PK
        int plant_id FK
        text serial_no UK
        text model
        text status
        bool self_healing
    }
    PARTS {
        int part_id PK
        text part_number UK
        text category
        numeric unit_cost
        int lead_time_days
    }
    COMPONENTS {
        int component_id PK
        int machine_id FK
        int part_id FK
        text position
        timestamptz installed_at
        timestamptz removed_at
        int expected_life_hours
    }
    SENSOR_TYPES {
        int sensor_type_id PK
        text code UK
        text unit
        float nominal_min
        float nominal_max
    }
    SENSORS {
        int sensor_id PK
        int machine_id FK
        int component_id FK
        int sensor_type_id FK
        int sampling_interval_s
    }
    MEASUREMENTS {
        int sensor_id PK
        timestamptz measured_at PK
        float value
        smallint quality
    }
    TECHNICIANS {
        int technician_id PK
        int plant_id FK
        text specialty
        smallint skill_level
    }
    FAULT_CAUSES {
        int cause_id PK
        text code UK
        text category
    }
    FAULTS {
        int fault_id PK
        int machine_id FK
        int component_id FK
        int root_cause_id FK
        smallint severity
        timestamptz detected_at
        timestamptz resolved_at
    }
    DIAGNOSES {
        int diagnosis_id PK
        int fault_id FK
        int technician_id FK
        int suspected_cause_id FK
        text method
        numeric confidence
    }
    WORK_ORDERS {
        int work_order_id PK
        int machine_id FK
        int fault_id FK
        int technician_id FK
        text wo_type
        text status
        numeric labor_hours
    }
    WORK_ORDER_PARTS {
        int work_order_id PK,FK
        int plant_id PK,FK
        int part_id PK,FK
        int quantity
        numeric unit_cost
    }
    INVENTORY {
        int plant_id PK
        int part_id PK
        int quantity_on_hand
        int reorder_level
    }
```

</details>

## Purpose

Predictive maintenance and remaining-useful-life (RUL) estimation need more than a model: they need a
data foundation that links **condition data** (sensor time series) to **events** (faults, diagnoses,
repairs) and **logistics** (parts, technicians). Public benchmarks such as NASA C-MAPSS and the IMS bearing
data sets ship as flat files; real plants keep this information in relational systems. This project
provides a realistic relational model for it:

- Measurements are partitioned by month, so months of high-frequency data stay cheap to query and to drop.
- The generator injects an exponential degradation curve before every fault, with a cause-specific sensor signature, so you
  can train or test detectors and RUL estimators against known ground truth (Q10, Q14, Q20).
- Diagnoses record both the machine's own hypothesis and the technician's, so you can measure how
  trustworthy automated, self-healing diagnosis is (Q16).
- Classical maintenance KPIs (MTBF, MTTR, availability, Pareto of causes) are the baseline any learned model must beat.

## Quick start

```bash
git clone https://github.com/Luka-T1/Maintenance.git && cd Maintenance
docker compose up --build        # starts Postgres 16, applies schema.sql, seeds ~700k measurements
psql postgresql://maint:maint@localhost:5432/maintenance -f queries/03_pareto_fault_causes.sql
```

Without Docker, point the generator at any Postgres after loading `schema.sql`:

```bash
pip install -e ".[dev]" && psql "$DATABASE_URL" -f schema.sql && maintenance-db-seed --dsn "$DATABASE_URL"
```

## How it works

| Path | Purpose |
| --- | --- |
| `schema.sql` | 14 tables with primary/foreign keys, CHECK constraints, partial and BRIN indexes, and comments on every table. |
| `src/maintenance_db/seed.py`, `catalog.py` | Deterministic generator (`--random-seed`). Faults follow a renewal process per machine; sensors drift along an exponential curve before each fault, go silent during downtime, and have dropouts, spikes and outages. Corrective and preventive work orders, parts, diagnoses and component replacements are derived from each fault. |
| `queries/` | 20 documented analytical queries (each starts with its business question). Time-relative queries use the data cut-off, not `now()`. |
| `tests/` | pytest: schema constraints, partition pruning, seed invariants, and every query runs and returns rows. |
| `docker-compose.yml` | Postgres plus a one-shot seeding container. |

Tests need a PostgreSQL server. They use `TEST_DATABASE_URL` if set (CI does), else a disposable
testcontainers Postgres if Docker is running, else the database tests are skipped with a clear message.
Each run works in a throw-away schema and drops it afterwards.

```bash
pytest            # uses TEST_DATABASE_URL, Docker or skips
ruff check . && ruff format --check .
```

### Queries

| # | Business question |
| --- | --- |
| 01 | MTBF per machine |
| 02 | MTTR by plant and severity (mean, median, p90) |
| 03 | Pareto of fault root causes with downtime |
| 04 | Monthly parts consumption with rolling average |
| 05 | Sensor anomalies by rolling z-score |
| 06 | Technician workload and balance |
| 07 | Downtime and availability per machine |
| 08 | Reorder alerts with days of cover |
| 09 | Repeat failures on the same component |
| 10 | Sensor shift before faults, per cause |
| 11 | Maintenance cost (parts + labour) per machine |
| 12 | Open work-order backlog and aging |
| 13 | Daily vibration trend with moving average |
| 14 | Component life consumption (RUL proxy) |
| 15 | Preventive versus corrective mix |
| 16 | Diagnosis accuracy and calibration, machine versus technician |
| 17 | First-time fix rate per technician |
| 18 | Sensor data gaps outside downtime |
| 19 | ABC classification of spare parts |
| 20 | Lead time of a simple threshold alarm before faults |

## Example results

Default seed (3 plants, 24 machines, 180 days, ~690k measurements, 95 faults).

**Q03: Pareto of fault causes**

| cause | faults | downtime_hours | share_pct | cumulative_pct |
| --- | ---: | ---: | ---: | ---: |
| BRG_WEAR | 18 | 172.7 | 18.9 | 18.9 |
| BRG_LUBE | 17 | 94.9 | 17.9 | 36.8 |
| PMP_LEAK | 16 | 119.1 | 16.8 | 53.7 |
| CTL_PSU | 11 | 56.9 | 11.6 | 65.3 |
| CTL_SW | 8 | 29.5 | 8.4 | 73.7 |
| PMP_CONT | 8 | 76.1 | 8.4 | 82.1 |

**Q16: Diagnosis accuracy**

| method | diagnoses | accuracy_pct | mean_confidence_pct | overconfidence_pts | avg_minutes_to_diagnose |
| --- | ---: | ---: | ---: | ---: | ---: |
| automated | 80 | 63.8 | 71.9 | 8.1 | 8 |
| manual | 95 | 74.7 | 78.6 | 3.8 | 101 |

**Q20: Warning given by a nominal-band threshold alarm**

| cause | faults | warned_pct | avg_lead_hours | min_lead_hours |
| --- | ---: | ---: | ---: | ---: |
| PMP_LEAK | 16 | 100 | 107.7 | 10.3 |
| BRG_WEAR | 18 | 100 | 69.9 | 28.2 |
| GBX_GEAR | 7 | 100 | 56.9 | 39.2 |
| MOT_OVLD | 6 | 100 | 10.1 | 2.4 |
| CTL_SW | 8 | 88 | 1.9 | 0.2 |

Results are synthetic and depend on the generator's parameters; they illustrate the queries, not real plants.

## References

- A. Saxena, K. Goebel, D. Simon, N. Eklund, "Damage propagation modeling for aircraft engine run-to-failure simulation", PHM 2008 (NASA C-MAPSS).
- J. Lee, H. Qiu, G. Yu, J. Lin, "Bearing Data Set", NASA Prognostics Data Repository (IMS, University of Cincinnati), 2007.
- Y. Lei et al., "Machinery health prognostics: A systematic review from data acquisition to RUL prediction", Mechanical Systems and Signal Processing 104, 2018.
- ISO 14224, Collection and exchange of reliability and maintenance data for equipment.
- ISO 13381-1, Condition monitoring and diagnostics of machines: Prognostics.
- PostgreSQL documentation: Table Partitioning; BRIN indexes.

Planned work is in the [issues](https://github.com/Luka-T1/Maintenance/issues).

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Luka Tomašević.
