import pytest
from sqlalchemy.exc import IntegrityError, DBAPIError
from app.postgres_store import migrate
from app.safety_store import insert_chart, install_reference, read_chart
from app.safety_fixtures import fixture
from app.safety_store import EvidenceUnavailable, require_reference


def test_schema(postgres_schema):
    migrate(postgres_schema)
    migrate(postgres_schema)
    with postgres_schema.begin() as c:
        c.exec_driver_sql("INSERT INTO medtwin_patients VALUES ('fixture','{}')")
        c.exec_driver_sql("INSERT INTO medtwin_safety_charts VALUES ('fixture',true,current_date)")
        for statement in [
            "INSERT INTO medtwin_patient_allergies VALUES ('other','metformin')",
            """INSERT INTO medtwin_patient_medications(patient_id,recorded_name,source,started,stopped)
               VALUES ('fixture','metformin','fixture',current_date,current_date-1)""",
            """INSERT INTO medtwin_patient_observations(patient_id,code,value,unit,source,quality,measured)
               VALUES ('fixture','egfr',42,'','synthetic','verified',current_date)""",
        ]:
            with pytest.raises(IntegrityError), c.begin_nested():
                c.exec_driver_sql(statement)


def test_chart_round_trip(postgres_schema):
    migrate(postgres_schema)
    with postgres_schema.begin() as c:
        install_reference(c)
        install_reference(c)
        c.exec_driver_sql("INSERT INTO medtwin_patients VALUES ('fixture','{}')")
        insert_chart(c, "fixture", fixture("declining"))
        chart = read_chart(c, "fixture")
        assert chart.conditions == ["type 2 diabetes"]
        assert chart.medications == fixture("declining").medications
        assert len(chart.observations) == 14
        assert read_chart(c, "other") is None
        from app.medication_reference import CATALOG
        assert c.exec_driver_sql("SELECT count(*) FROM medtwin_safety_sources").scalar_one() == len(CATALOG)
        with pytest.raises(EvidenceUnavailable), c.begin_nested():
            c.exec_driver_sql("UPDATE medtwin_drug_interaction_rules SET source_section='conflict'")
            require_reference(c)
        with pytest.raises(DBAPIError), c.begin_nested():
            c.exec_driver_sql("DELETE FROM medtwin_safety_sources")
        with pytest.raises(EvidenceUnavailable), c.begin_nested():
            c.exec_driver_sql("UPDATE medtwin_medication_references SET evidence='{}'")
            require_reference(c)
        require_reference(c)
        c.exec_driver_sql("""UPDATE medtwin_medication_references
            SET evidence=evidence - 'monitoring' - 'renal_precautions' WHERE version=103""")
        install_reference(c)
        with pytest.raises(EvidenceUnavailable), c.begin_nested():
            c.exec_driver_sql("UPDATE medtwin_medication_references SET evidence=evidence-'serious_warnings'")
            require_reference(c)
