from rdflib import Graph, Namespace

HOSP = Namespace("http://example.org/hospital#")
g = Graph().parse("kb.ttl")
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

def r4(G):
    # the robot may do a task if it is capable, the destination is reachable
    # from where the robot is, and the task is NOT blocked by a restriction
    for robot, _, task in G.triples((None, HOSP.capableFor, None)):
        for _, _, start in G.triples((robot, HOSP.locatedIn, None)):
            for _, _, dest in G.triples((task, HOSP.destination, None)):
                if (start, HOSP.reachable, dest) in G and (task, HOSP.blockedByRestriction, dest) not in G:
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

# Two passes: R4 uses "not blocked", so every blocked fact must be finished first.
KG1, why1 = forward_chain(g, [r1_base, r1_step, r2, r3])
KG, why2 = forward_chain(KG1, [r4])
why = {**why1, **why2}

def proof(t, depth=0):
    pad = "    " * depth
    if t in g:
        print(pad + " ".join(short(x) for x in t), "   [stated]")
    else:
        rule, body = why[t]
        print(pad + " ".join(short(x) for x in t), f"   [{rule}]")
        for b in body:
            proof(b, depth + 1)

allowed = sorted(short(t) for _, _, t in KG.triples((HOSP.Robot1, HOSP.mayDo, None)))
print(len(allowed), "tasks allowed:", allowed)
refused = sorted(short(t) for t, _, _ in KG.triples((None, HOSP.destination, None)) if (HOSP.Robot1, HOSP.mayDo, t) not in KG)
print(len(refused), "tasks refused:", refused)

print()
proof((HOSP.Robot1, HOSP.mayDo, HOSP.Task02))