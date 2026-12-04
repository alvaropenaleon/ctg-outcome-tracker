
# Official data contract fixtures

Synthetic fixtures representing selected structural and
statistical characteristics of the Closing the Gap data
contracts.

## Purpose

These fixtures support deterministic development and regression testing without requiring redistribution of the original source datasets.

## Fixtures

| File | Coverage |
|---|---|
| target-08.csv | Employment rates, counts, demographic dimensions and projections |
| target-11.csv | Detention rates, fractional counts, financial years, uncertainty and categorical assessments |
| unavailable-target-09b.json | Framework target without available observations |

## Constraints

- All observation values are synthetic.
- The fixtures must never be presented as official statistics.
- Missing-value markers must remain distinguishable from zero.
- Assessment codes must not be interpreted without verified mappings.
- Actual observations and regression estimates require different validation rules.
- Unsupported demographic combinations must not be inferred.
- These fixtures represent selected source characteristics rather than complete publisher datasets.
- Fixture structures do not define the final database schema.

## Original source verification

The original July 2026 datasets are retained outside version control and independently checked using:

- scripts/reconcile_target_08.py
- scripts/reconcile_target_11.py

Refer to docs/data/source-contracts.md for source references, fingerprints, reconciliation results and statistical constraints.
