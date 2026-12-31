# Follow a retry through one attempt

The saga receives a retry. A dispatcher asks the ledger to make the change.
Three components have the expected roles. Did the same job reach the ledger
on the same attempt?

Use invented identifiers only. Save the following object in `retry.json`.
From the repository root, use the pinned Python environment and `PYTHONPATH`
in [Records and replay](../ADOPTION.md#records-and-replay). Run
`python -B -m tools.handoff < retry.json` in a POSIX shell.

~~~json
{
  "case": "Delegate routes",
  "job": "order-6",
  "attempt": 2,
  "step": 7,
  "events": [
    {"kind": "receive", "actor": "saga", "job": "order-6", "attempt": 2},
    {"kind": "send", "actor": "saga", "to": "dispatcher", "job": "order-6", "attempt": 2},
    {"kind": "send", "actor": "dispatcher", "to": "ledger", "job": "order-6", "attempt": 2},
    {"kind": "write", "actor": "ledger", "job": "order-6", "attempt": 2}
  ]
}
~~~

In this synthetic example the sequence matches. Change only the last
attempt to 3. The three role checks still return true. The sequence now
differs at position 3, the fourth event. Remove the write instead and the
matching prefix is incomplete. Append a second write and the first
unexpected event is at position 4.

For a direct handoff, choose `Owner coordinates`, send from `saga` to
`ledger` and omit the dispatcher event. Choose any case name from the
[role walkthrough](retry_roles.py). The checker expects receipt, a send
wherever the next component differs, and exactly one write. It uses the
supplied order. It never repairs, filters or merges logs.

## Read the result

* `expected` follows the receiver, coordinator and writer in the role inputs.
  `log` preserves the supplied object. `first_difference` uses zero-based
  positions and is null for a match.
* `roles` contains the original requests, evidence gaps and reader traces.
  `denied` and `gaps` can overlap. Try `Disputed retry` at step 8. The
  closed window prevents retry even while the receiver is disputed.
* `matches_example` requires a matching sequence and three true role
  results with no evidence gaps. The step applies only to the retry.
  A send is an assumed transfer in this exercise. The log cannot prove
  delivery, a committed write, a reliable design or an effect on availability.
  Every result remains unqualified.

An attempt log describes one sequence. To check whether a design **admits**
an indirect route to mutable state, [trace a dependency path](dependency_paths.md)
under a separate, explicit layering rule.

## Input limits

Use exactly the fields shown. Supply one UTF-8 JSON object of at most
16,384 bytes, with distinct keys and zero through eight events. A send
alone has a `to` field. Job and component identifiers start with a lowercase
ASCII letter and can contain lowercase ASCII letters, digits or hyphens,
up to 32 characters. Attempt numbers range from 1 to 1,000,000. Retry
steps are integers from −99,999 through 99,999. These are input limits
for this exercise. The retry window itself includes steps 0 through 7.

A valid comparison exits with status 0 even for a mismatch. Invalid input
exits with status 2 and no response on standard output.
