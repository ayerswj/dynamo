import sys
sys.path.insert(0, "/app/pipeline")

from ingestion import load_events
from normalizer import normalize
from aggregator import aggregate
from serializer import serialize


def main():
    records = load_events("/app/data/events.csv")
    records = normalize(records)
    result = aggregate(records)
    serialize(result, "/app/report.json")


if __name__ == "__main__":
    main()
