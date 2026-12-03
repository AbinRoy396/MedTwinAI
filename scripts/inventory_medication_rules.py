"""Export the local medication evidence backlog without scoring patient records."""

import json
from dataclasses import asdict
from enum import Enum

from ai.drugs.drug_database import (
    COMBINATION_PRODUCTS,
    DRUG_CATALOG_VERSION,
    DRUG_DATABASE,
    DRUG_DISEASE_CONTRAINDICATIONS,
    DRUG_INTERACTIONS,
    HEPATIC_DOSING_GUIDELINES,
    RENAL_DOSING_GUIDELINES,
)


def inventory():
    for name, drug in DRUG_DATABASE.items():
        for kind, entries in (
            ("drug_contraindication", drug.contraindications),
            ("adverse_reaction", drug.adverse_reactions),
            ("dosing", drug.dosing),
        ):
            for entry in entries:
                yield kind, name, asdict(entry)
    for entry in DRUG_DISEASE_CONTRAINDICATIONS:
        yield "global_contraindication", entry.drug, asdict(entry)
    for entry in DRUG_INTERACTIONS:
        yield "interaction", f"{entry.drug_a}/{entry.drug_b}", asdict(entry)
    for kind, table in (("renal", RENAL_DOSING_GUIDELINES), ("hepatic", HEPATIC_DOSING_GUIDELINES)):
        for drug, rules in table.items():
            for context, guidance in rules.items():
                yield kind, drug, {"context": context, "guidance": guidance}
    for alias, (ingredients, reference) in COMBINATION_PRODUCTS.items():
        yield "ingredient_mapping", alias, {"ingredients": ingredients, "catalog_reference": reference}


def encode_enum(value):
    if isinstance(value, Enum):
        return value.value
    raise TypeError(type(value).__name__)


if __name__ == "__main__":
    print(json.dumps({
        "catalog_version": DRUG_CATALOG_VERSION,
        "status": "Local claims for source adjudication. Inclusion does not establish clinical validity.",
        "entries": [{"kind": kind, "subject": subject, "rule": rule} for kind, subject, rule in inventory()],
    }, indent=2, default=encode_enum, allow_nan=False))
