"""Patient-scoped SQL projections. The caller owns the authorized transaction."""
from sqlalchemy import text

from .medication_reference import CATALOG
from .safety_chart import Chart
from .safety_rules import resolve

from .medication_expansion import EFFECT_SECTIONS, PAIRS

RULE = "medication-safety-1.1.0"


def interactions(key):
    legacy = {"metformin": {"topiramate": "7"}, "lisinopril": {"losartan": "7.4"},
              "losartan": {"lisinopril": "7.4"}}
    return legacy.get(key, {partner: item[0] for partner, item in PAIRS.get(key, {}).items()})
FIELDS = {
    "medications": ("patient_medications", "recorded_name,strength,formulation,route,schedule,started,stopped,source"),
    "observations": ("patient_observations", "code,measured,value,unit,quality,source"),
    "symptoms": ("patient_symptoms", "symptom,onset_day,source"),
    "conditions": ("patient_conditions", "condition_name"),
    "allergies": ("patient_allergies", "allergen"),
}


def install_reference(conn):
    for key, label in CATALOG.items():
        _install_product(conn, key, label)
    require_reference(conn)


def _install_product(conn, key, label):
    rule = RULE if key == "metformin" else f"{RULE}-{key}"
    params = dict(id=label.drug_id, name=label.generic_name, form=label.formulation,
                  route=label.route, version=label.version, url=label.source,
                  retrieved=label.retrieved, evidence=label.model_dump_json(), rule=rule,
                  bundle=RULE)
    for statement in [
        "INSERT INTO medtwin_medications VALUES (:id,:name,:form,:route)",
        "INSERT INTO medtwin_medication_ingredients VALUES (:id,:name)",
        """INSERT INTO medtwin_medication_references VALUES
           (:id,:version,'US',:url,:retrieved,CAST(:evidence AS jsonb))""",
        "INSERT INTO medtwin_clinical_rule_versions VALUES (:rule,:id,:version)",
        "INSERT INTO medtwin_safety_sources VALUES (:bundle,:id,:version,CAST(:evidence AS jsonb))",
    ]:
        conn.execute(text(statement + " ON CONFLICT DO NOTHING"), params)
    for partner, section in interactions(key).items():
        conn.execute(text("""INSERT INTO medtwin_drug_interaction_rules VALUES (:rule,:partner,:section)
            ON CONFLICT DO NOTHING"""), dict(rule=rule, partner=partner, section=section))
    for effect in label.selected_adverse_effects_section_6_1:
        conn.execute(text("""INSERT INTO medtwin_adverse_effect_references
          VALUES (:rule,:effect,:section) ON CONFLICT DO NOTHING"""),
          dict(rule=rule, effect=effect, section=EFFECT_SECTIONS.get(key, "6.1")))


class EvidenceUnavailable(ValueError):
    pass


def require_reference(conn):
    rows = conn.execute(text("""SELECT s.drug_id, s.summary, r.evidence FROM medtwin_safety_sources s
        JOIN medtwin_medication_references r USING(drug_id,version)
        WHERE s.rule_version=:rule AND r.source_url=s.summary->>'source'
          AND r.jurisdiction=s.summary->>'jurisdiction'
          AND r.version=(s.summary->>'version')::int
          AND r.retrieved_at=(s.summary->>'retrieved')::date"""), dict(rule=RULE))
    stored = {r.drug_id: r for r in rows}
    for key, item in CATALOG.items():
        row = stored.get(item.drug_id)
        expected = item.model_dump(mode="json")
        # Migration 013 stored the same metformin SPL before these two fields existed.
        allowed = [expected]
        if key == "metformin":
            allowed.append({k: v for k, v in expected.items() if k not in {"monitoring", "renal_precautions"}})
        if not row or row.summary != expected or row.evidence not in allowed:
            raise EvidenceUnavailable("Reference snapshot unavailable or changed")
    rules = {RULE if k == "metformin" else f"{RULE}-{k}": k for k in CATALOG}
    for table, expected_rows in (
        ("medtwin_drug_interaction_rules", {(r, partner, section) for r, k in rules.items()
                                            for partner, section in interactions(k).items()}),
        ("medtwin_adverse_effect_references", {(r, effect, EFFECT_SECTIONS.get(k, "6.1"))
            for r, k in rules.items() for effect in CATALOG[k].selected_adverse_effects_section_6_1}),
        ("medtwin_clinical_rule_versions", {(r, CATALOG[k].drug_id, CATALOG[k].version) for r, k in rules.items()}),
    ):
        actual = conn.execute(text(f"SELECT * FROM {table} WHERE rule_version = ANY(:rules)"),
                              dict(rules=list(rules)))
        if {tuple(row) for row in actual} != expected_rows:
            raise EvidenceUnavailable("Conflicting or missing rule evidence")
    if len(stored) != len(CATALOG):
        raise EvidenceUnavailable("Reference snapshot unavailable or changed")


def insert_row(conn, patient, field, item):
    table, columns = FIELDS[field]
    data = item.model_dump() if hasattr(item, "model_dump") else {columns: item}
    if field == "medications":
        columns += ",drug_id"
        data["drug_id"] = resolve(item)
    values = ",".join(":" + name for name in columns.split(","))
    conn.execute(text(f"INSERT INTO medtwin_{table}(patient_id,{columns}) VALUES (:patient,{values})"),
                 dict(patient=patient, **data))


def insert_chart(conn, patient, chart):
    conn.execute(text("INSERT INTO medtwin_safety_charts(patient_id,synthetic,as_of) VALUES (:p,true,:day)"),
                 dict(p=patient, day=chart.as_of))
    for field in FIELDS:
        for item in getattr(chart, field):
            insert_row(conn, patient, field, item)


def read_chart(conn, patient):
    params = dict(p=patient)
    day = conn.execute(text("SELECT as_of FROM medtwin_safety_charts WHERE patient_id=:p"), params).scalar()
    if day is None:
        return None
    data = {}
    for field, (table, columns) in FIELDS.items():
        rows = conn.execute(text(f"SELECT {columns} FROM medtwin_{table} WHERE patient_id=:p ORDER BY {columns}"), params)
        data[field] = rows.scalars().all() if "," not in columns else rows.mappings().all()
    return Chart(synthetic=True, as_of=day, **data)
