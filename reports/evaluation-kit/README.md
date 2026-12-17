# Evaluation datasets and tasks

The [manifest](manifest.json) describes the nine synthetic CSVs and records their SHA-256 hashes. The [Spark checks](fixture-checks.json) establish expected values. The [evaluation summary](../../docs/evaluation.md#user-feedback) reports participant feedback separately.

| Input | Purpose |
|---|---|
| [01-service](datasets/01-service.csv) | Compare compensation and resolution time across channels |
| [02-sensors](datasets/02-sensors.csv) | Inspect two numerical distributions and their relationship |
| [03-categories](datasets/03-categories.csv) | Compare channel and region counts |
| [04-identifiers](datasets/04-identifiers.csv) and [05-constants](datasets/05-constants.csv) | Check cases where no chart is suggested |
| [06-many-categories](datasets/06-many-categories.csv) | Check the category limit and revenue distribution |
| [07-mixed-values](datasets/07-mixed-values.csv) | Explore ambiguous dates and mixed values |
| [08-usability](datasets/08-usability.csv) | Profile, clean and export a summary |
| [09-malformed](datasets/09-malformed.csv) | Interpret an invalid record and recover with a valid upload |

## Earlier workflow

The usability tasks covered file selection, quality counts, cleaning, chart interpretation, summary export and recovery from a malformed row. A task counted as independent when the participant completed it and explained the result without help.

In case 08, two of twelve amounts are missing (16.67%). The ten recorded amounts total 570. Filling both gaps with 57 before removing the duplicate leaves eleven rows with no missing cells or duplicates. Case 09 has three fields on line two under a two-field header.

The chart review covered cases 01–07. Initial preferences were reconstructed from the conversation and kept separate from the later usefulness judgements. Each displayed chart contributed one judgement. Cases without charts were considered separately.

## Revised workflow

The practitioner compared chart choices on case 01 and tried cleaning and export on case 08. The [proposed controlled study](revision.md) describes further validation beyond that session.
