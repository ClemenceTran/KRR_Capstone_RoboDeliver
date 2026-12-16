from pathlib import Path
from rdflib import Graph, Namespace

BASE_DIR = Path(__file__).resolve().parent

KB_FILE = BASE_DIR / "robodeliver_model" / "kb.ttl"
#SENSOR_FILE = BASE_DIR / "sensors.ttl"
SENSOR_FILE = BASE_DIR / "sensors_experiment.ttl"

HOSP = Namespace("http://example.org/hospital#")

g = Graph()
g.parse(str(KB_FILE), format="turtle")

short = lambda x: x.n3(g.namespace_manager)

def r1_base(G):
    for a, _, b in G.triples((None, HOSP.adjacentTo, None)):
        yield (a, HOSP.reachable, b), "R1a", [(a, HOSP.adjacentTo, b)]

def r1_step(G):
    for a, _, b in G.triples((None, HOSP.adjacentTo, None)):
        for _, _, c in G.triples((b, HOSP.reachable, None)):
            yield (a, HOSP.reachable, c), "R1b", [(a, HOSP.adjacentTo, b), (b, HOSP.reachable, c)]

def r2(G):
    # the robot is capable for a task if it has a capability that the task requires
    for robot, _, cap in G.triples((None, HOSP.hasCapability, None)):
        for task, _, _ in G.triples((None, HOSP.requiresCapability, cap)):
            yield (robot, HOSP.capableFor, task), "R2", [(robot, HOSP.hasCapability, cap), (task, HOSP.requiresCapability, cap)]

def r3(G):
    # default: a task to a zone the robot is restricted in is blocked...
    for robot, _, zone in G.triples((None, HOSP.restrictedIn, None)):
        for task, _, _ in G.triples((None, HOSP.destination, zone)):
            for _, _, prio in G.triples((task, HOSP.hasPriority, None)):
                # ...except when the task is Urgent
                if prio != HOSP.Urgent:
                    yield (task, HOSP.blockedByRestriction, zone), "R3", [(robot, HOSP.restrictedIn, zone), (task, HOSP.destination, zone), (task, HOSP.hasPriority, prio)]

def r5(G):
    # approach B only: a person detected in the destination zone puts the task on hold
    for task, _, zone in G.triples((None, HOSP.destination, None)):
        if (zone, HOSP.hasHumanStatus, HOSP.Present) in G:
            yield (task, HOSP.heldForPerson, zone), "R5", [(task, HOSP.destination, zone), (zone, HOSP.hasHumanStatus, HOSP.Present)]

def r4(G):
    # the robot may do a task if it is capable, the destination is reachable
    # from where the robot is, and the task is NOT blocked by a restriction
    # and NOT held because a person is present
    for robot, _, task in G.triples((None, HOSP.capableFor, None)):
        for _, _, start in G.triples((robot, HOSP.locatedIn, None)):
            for _, _, dest in G.triples((task, HOSP.destination, None)):
                if (start, HOSP.reachable, dest) in G and (task, HOSP.blockedByRestriction, dest) not in G and (task, HOSP.heldForPerson, dest) not in G:
                    yield (robot, HOSP.mayDo, task), "R4", [(robot, HOSP.capableFor, task), (robot, HOSP.locatedIn, start), (task, HOSP.destination, dest), (start, HOSP.reachable, dest)]

def forward_chain(stated, rules):
    G = Graph(); G += stated
    why = {}
    while True:
        new = [(h, r, body) for rule in rules for h, r, body in rule(G) if h not in G]
        if not new:
            return G, why
        for h, r, body in new:
            if h not in G:
                G.add(h); why[h] = (r, body)

def run(kb, with_sensors=False):
    stated = Graph()
    stated += kb

    if with_sensors:
        # Replace old human-status facts with the updated snapshot.
        for triple in list(stated.triples(
            (None, HOSP.hasHumanStatus, None)
        )):
            stated.remove(triple)

        stated.parse(
            str(SENSOR_FILE),
            format="turtle"
        )

    KG1, why1 = forward_chain(
        stated, [r1_base, r1_step, r2, r3, r5]
    )
    KG, why2 = forward_chain(KG1, [r4])

    return KG, {**why1, **why2}

KG, why = run(g)                              # approach A: graph only
KG_B, why_B = run(g, with_sensors=True)       # approach B: graph + sensors
g_B = Graph()
g_B += g

for triple in list(g_B.triples(
    (None, HOSP.hasHumanStatus, None)
)):
    g_B.remove(triple)

g_B.parse(str(SENSOR_FILE), format="turtle")  # stated facts of approach B

def decide(task, with_sensors=False, robot=HOSP.Robot1):
    """Returns ("allowed" or "refused", [reasons]) for a task like "Task18"."""
    KG_ = KG_B if with_sensors else KG
    t = HOSP[task] if isinstance(task, str) else task
    dest = g.value(t, HOSP.destination)
    start = g.value(robot, HOSP.locatedIn)
    if (robot, HOSP.mayDo, t) in KG_:
        reasons = ["capable, destination reachable, no restriction in the way"]
        if (robot, HOSP.restrictedIn, dest) in g:
            reasons = ["restricted zone, but the task is Urgent (exception)"]
        return "allowed", reasons
    reasons = []
    if (robot, HOSP.capableFor, t) not in KG_:
        reasons.append("robot lacks the required capability")
    if start is None:
        reasons.append("robot location unknown")
    elif dest is not None and (start, HOSP.reachable, dest) not in KG_:
        reasons.append("destination unreachable")
    if (t, HOSP.blockedByRestriction, dest) in KG_:
        reasons.append("restricted zone and the task is not Urgent")
    if (t, HOSP.heldForPerson, dest) in KG_:
        reasons.append("a person is present in the destination zone: task on hold")
    return "refused", reasons

def proof(t, depth=0, w=None, st=None):
    w = why if w is None else w          # derived facts: approach A by default
    st = g if st is None else st         # stated facts: approach A by default
    pad = "    " * depth
    if t in st:
        print(pad + " ".join(short(x) for x in t), "   [stated]")
    else:
        rule, body = w[t]
        print(pad + " ".join(short(x) for x in t), f"   [{rule}]")
        for b in body:
            proof(b, depth + 1, w, st)

if __name__ == "__main__":
    print("task    approach A (graph only)    |    approach B (graph + sensors)")
    for i in range(1, 21):
        name = f"Task{i:02d}"
        a, ra = decide(name)
        b, rb = decide(name, with_sensors=True)
        print(name, a, "|", b, "-", "; ".join(rb) if b == "refused" else "")
    print()
    proof((HOSP.Robot1, HOSP.mayDo, HOSP.Task02))
    print()
    print("Why is Task11 no longer held in approach B?")

    task11_hold = (
        HOSP.Task11,
        HOSP.heldForPerson,
        HOSP.Reception
    )

    if task11_hold in why_B:
        proof(task11_hold, w=why_B, st=g_B)
    else:
        print("No human-presence hold was derived for Task11.")

    print(
        "Reception status in updated snapshot:",
        g_B.value(HOSP.Reception, HOSP.hasHumanStatus)
    )