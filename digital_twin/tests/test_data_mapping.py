from digital_twin.data_mapping import row_to_snapshot


def test_uci_aliases_map_to_snapshot_sections():
    snapshot, label = row_to_snapshot(
        {
            "id": 7,
            "age": 63,
            "trestbps": 145,
            "thalach": 150,
            "target": 1,
        },
        row_number=1,
    )

    assert snapshot["patient_id"] == "7"
    assert snapshot["vitals"][0]["systolic_bp"] == 145
    assert snapshot["vitals"][0]["heart_rate"] == 150
    assert label == 1


def test_missing_patient_id_gets_stable_row_id():
    snapshot, label = row_to_snapshot({"age": 40, "label": 0}, row_number=3)

    assert snapshot["patient_id"] == "row-3"
    assert snapshot["age"] == 40
    assert label == 0
