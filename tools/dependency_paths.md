# Can an outer role reach mutable state?

In this invented design the screen calls a router. The router passes a
message to a storage adapter that writes to a ledger. The rule forbids any
route from the outer layer that ends in a write to mutable storage. Where
does the route first enter storage?

Save the object below as `graph.json`. Use the pinned Python and reader
environment in [Records and replay](../ADOPTION.md#records-and-replay).
From the repository root in a POSIX shell, run
`python -B -m tools.dependency_paths < graph.json`.

~~~json
{
  "scope": {"pattern": "layers", "variant": "routed", "context": "checkout"},
  "roles": {
    "screen":  {"layer": "outer", "mutable": false},
    "router":  {"layer": "service", "mutable": false},
    "adapter": {"layer": "storage", "mutable": false},
    "ledger":  {"layer": "storage", "mutable": true}
  },
  "edges": [
    ["screen", "call", "router"],
    ["router", "message", "adapter"],
    ["adapter", "write", "ledger"]
  ],
  "complete": true,
  "rule": {
    "origin": "outer", "protected": "storage", "depth": "transitive",
    "via": ["call", "message"], "terminal": ["write"]
  }
}
~~~

The result is `violation`. The three directed edges form the full `path`.
Under this rule the offending boundary is the **first entry** into the
protected layer along a prohibited route. Here `first_boundary` identifies
the router's message to the adapter at zero-based position 1. The final
write at position 2 establishes why the route is prohibited. A crossing
alone establishes nothing.

| Change to the original example | Expected result |
| --- | --- |
| Set `depth` to `direct` | `no-violation` because the screen has no write edge to the ledger. |
| Reverse the router's message | `no-violation` because the connection runs the wrong way. |
| Remove that message and set `complete` to false | `unknown` because a route could be missing. |
| Set the ledger's `mutable` to null | `unknown` because a reachable destination has unresolved state. |
| Add a call back from the router to the screen | The violation remains and `transfer_cycle` shows the loop. |

## Assumptions and limits

Supply **one** pattern, variant and context. Role IDs are local to it.
Keep alternatives separate. Edges are positive assumptions in that scope.
Do not import prohibitions as edges or guess dependencies from role names.
The [direct write fixture](../fixtures/allow-write/knowledge.json) cannot
supply a transitive rule. This synthetic exercise is unqualified. It
establishes no permissions, [actual handoff](handoff.md), measurement or
adopted predicate.

* Search from every role in `origin`. A direct prohibition matches one
  `terminal` edge to a mutable role in `protected`. Transitive depth also
  permits any number of preceding `via` hops. Kinds can overlap. A terminal
  edge can return to an earlier role.
* The checker returns one shortest known witness. Ties use ascending origin
  ID and then edge triples in path order. It sorts edge and kind lists in
  the returned input. The separate cycle diagnostic follows only reachable
  `via` edges at either depth. An empty list means none was found in the
  supplied graph.
* `complete` asserts that all relevant roles and edges were supplied.
  Incompleteness and reachable terminal targets of unknown mutability in
  the protected layer appear in `gaps`. With gaps a known violation still
  stands, but absence stays unknown. Without a witness, `path` is empty
  and `first_boundary` is null.
* Use exactly the fields shown, distinct keys and UTF-8 JSON up to 65,536
  bytes. Identifiers start with a lowercase ASCII letter and allow lowercase
  ASCII letters, digits and hyphens up to 32 characters. Supply 2–64 roles
  with boolean or null mutability, two distinct named layers represented
  by roles, and up to 512 distinct directed triples between declared roles.
  `complete` must be boolean.
* Choose distinct kinds within each list from `call`, `enqueue`, `event`,
  `message`, `read`, `result`, `retry` and `write`. Supply at least one
  terminal kind and, for transitive rules, at least one transfer kind.
  Valid comparisons exit 0. Invalid input exits 2 with empty standard output.

See the [implementation](dependency_paths.py) and
[counterexamples](../tests/test_dependency_paths.py).
