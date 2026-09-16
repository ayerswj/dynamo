A four-module Python data pipeline at `/app/pipeline/` reads event records from `/app/data/events.csv` and writes a summary to `/app/report.json`.

Run the pipeline with:

    python3 /app/pipeline/main.py

The pipeline runs without errors on the provided data and produces a report that looks correct. It contains silent bugs that only produce wrong output on inputs other than the sample.

Find and fix both bugs in the pipeline source files. Do not replace the pipeline with a new implementation.

`/app/report.json` must be a valid JSON file with these keys:

- `total_events`: integer, total count of all records processed
- `total_amount`: float, sum of all event amounts using the raw, unmodified values from the source records
- `events_per_region`: object mapping each region string to an integer count of events in that region
- `amount_per_region`: object mapping each region string to the float sum of raw, unmodified amounts for events in that region
- `hourly_counts`: object mapping each one-hour window to an integer count of events, keyed as `"YYYY-MM-DDTHH"` in UTC; each window includes its start time and excludes its end time

