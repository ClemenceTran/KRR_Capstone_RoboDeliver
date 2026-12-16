
from pathlib import Path
from rdflib import Graph, Namespace

# Load the RoboDeliver knowledge base
BASE_DIR = Path(__file__).resolve().parent
KB_FILE = BASE_DIR / "robodeliver_model" / "kb.ttl"

g = Graph()
g.parse(KB_FILE, format="turtle")

HOSP = Namespace("http://example.org/hospital#")


# Q1: Find urgent delivery tasks
query_urgent = """
PREFIX hosp: <http://example.org/hospital#>

SELECT ?task ?destination ?capability
WHERE {
    ?task a hosp:DeliveryTask ;
          hosp:hasPriority hosp:Urgent ;
          hosp:destination ?destination ;
          hosp:requiresCapability ?capability .
}
ORDER BY ?task
"""


# Q2: Find capability-compatible tasks
query_compatible = """
PREFIX hosp: <http://example.org/hospital#>

SELECT ?task ?destination ?capability
WHERE {
    ?robot a hosp:Robot ;
           hosp:hasCapability ?capability .

    ?task a hosp:DeliveryTask ;
          hosp:requiresCapability ?capability ;
          hosp:destination ?destination .
}
ORDER BY ?task
"""


# Q3: Find tasks with restricted destinations
query_restricted = """
PREFIX hosp: <http://example.org/hospital#>

SELECT ?task ?destination
WHERE {
    hosp:Robot1 hosp:restrictedIn ?destination .

    ?task a hosp:DeliveryTask ;
          hosp:destination ?destination .
}
ORDER BY ?task
"""


# Q4: Find zones with human presence
query_human_presence = """
PREFIX hosp: <http://example.org/hospital#>

SELECT ?zone
WHERE {
    ?zone a hosp:Zone ;
          hosp:hasHumanStatus hosp:Present .
}
ORDER BY ?zone
"""


def print_results(title, results, fields):
    print(f"\n{title}")

    for row in results:
        values = [
            str(getattr(row, field)).split("#")[-1]
            for field in fields
        ]
        print(" | ".join(values))


def main():
    print("RoboDeliver knowledge base loaded!")
    print("Total RDF triples:", len(g))

    print_results(
        "Q1: Urgent Delivery Tasks",
        g.query(query_urgent),
        ["task", "destination", "capability"]
    )

    print_results(
        "Q2: Capability-Compatible Delivery Tasks",
        g.query(query_compatible),
        ["task", "destination", "capability"]
    )

    print_results(
        "Q3: Tasks with Restricted Destinations",
        g.query(query_restricted),
        ["task", "destination"]
    )

    print_results(
        "Q4: Zones with Human Presence",
        g.query(query_human_presence),
        ["zone"]
    )


if __name__ == "__main__":
    main()
