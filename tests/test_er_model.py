"""The ER model in docs/render_er.py must agree with schema.sql."""

import importlib.util

import psycopg
import pytest

from conftest import ROOT

spec = importlib.util.spec_from_file_location("render_er", ROOT / "docs" / "render_er.py")
er = importlib.util.module_from_spec(spec)
spec.loader.exec_module(er)

N_TO_1 = {name: r for name, r in er.RELATIONSHIPS.items() if r[4]}


def foreign_keys(db):
    rows = db.execute(
        "SELECT c.conrelid::regclass::text, a.attname, c.confrelid::regclass::text, a.attnotnull"
        " FROM pg_constraint c JOIN pg_attribute a ON a.attrelid = c.conrelid"
        " AND a.attnum = ANY (c.conkey)"
        " WHERE c.contype = 'f' AND c.conparentid = 0"
        " AND c.connamespace = current_schema()::regnamespace"
    ).fetchall()
    return {f"{table}.{column}": not_null for table, column, _, not_null in rows}


def test_committed_diagram_is_current():
    assert er.OUT.read_text(encoding="utf-8") == er.render()


def test_every_foreign_key_is_in_the_model(db):
    junction = {"inventory.plant_id", "inventory.part_id"} | {
        f"work_order_parts.{c}" for c in ("work_order_id", "plant_id", "part_id")
    }
    assert set(foreign_keys(db)) - junction == {r[4] for r in N_TO_1.values()}


@pytest.mark.parametrize("name", N_TO_1)
def test_cardinality_matches_nullability(db, name):
    holder, card, _ = N_TO_1[name][3][0]
    fk = N_TO_1[name][4]
    assert card.endswith(",1")
    subtype = er.ENTITIES[holder][2] == "subtype"
    assert foreign_keys(db)[fk] == (card == "1,1" and not subtype)


def test_automated_diagnosis_cannot_name_a_technician(db):
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute(
            "UPDATE diagnoses SET technician_id = (SELECT min(technician_id) FROM technicians)"
            " WHERE method = 'automated'"
        )


def test_preventive_order_cannot_reference_a_fault(db):
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute(
            "UPDATE work_orders SET fault_id = (SELECT min(fault_id) FROM faults)"
            " WHERE wo_type = 'preventive'"
        )


def test_only_stocked_parts_can_be_consumed(db):
    part = db.execute(
        "INSERT INTO parts (part_number, name, category, unit_cost)"
        " VALUES ('NOT-STOCKED', 'Unstocked part', 'seal', 1) RETURNING part_id"
    ).fetchone()[0]
    try:
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            db.execute(
                "INSERT INTO work_order_parts"
                " SELECT min(work_order_id), (SELECT min(plant_id) FROM plants), %s, 1, 1"
                " FROM work_orders",
                (part,),
            )
    finally:
        db.execute("DELETE FROM parts WHERE part_id = %s", (part,))
