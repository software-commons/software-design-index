# Software Design Index

Compare ways to organize software responsibilities, state and dependencies.

The [adopted review process](ADOPTION.md) includes executable, synthetic examples for allow-write, route-retry, retain-single-writer, compare-availability. The charter below describes intended coverage. Scientific review, qualification and distribution remain open.

## Check a design reference

Use the [companion study](research/study.md) to inspect exact editions and
reproduce a passage by line number. Compare stated responsibilities and
direct access rules before testing an indirect route. Evidence decisions
remain open.

## Intended coverage

Architectural and design patterns, component roles, interfaces between roles, constraints and tradeoffs.

Algorithm bounds, team procedures and claims about a particular installation are outside scope.

## Illustrative questions

- Which component coordinates a retry after a partial update?
- Where does a layered design allow state to change?

## Compare retry and write responsibilities

Suppose a retry arrives just before the compensation window closes. Can the
component receiving it also change the ledger? Compare the synthetic cases
offline from the repository root. Use the Python environment and verified
Commons Engine checkout in [Records and replay](ADOPTION.md#records-and-replay).

```sh
export PYTHONPATH="$READER"
python -B -m tools.retry_roles
python -B -m tools.retry_roles --step 8
python -B -m tools.retry_roles --step 0 --json
```

Use the full option names and supply at most one retry step per run.
A repeated step fails without printing a result.

Read the first two rows together. At the default step 7, both arrangements
meet three separate conditions. Each column tests one proposed responsibility.

| Column | Question in the fixture | Change to try in the table |
| --- | --- | --- |
| [Retry](fixtures/route-retry/knowledge.json) | Does `saga` receive the retry after partial completion at a step from 0 through 7? | In **Owner gets retry**, `ledger` fails this check. At step 8 the window closes even for `saga`. |
| [One](fixtures/retain-single-writer/knowledge.json) | Is `ledger` the sole writer? It can coordinate its own writes. A coordinating `dispatcher` must route them back to it (the **Back** column). | In **No return route**, the writer stays the same but delegation fails. |
| [Write](fixtures/allow-write/knowledge.json) | Is that writer `ledger`, acting as `writer` or `compensator` at layer 0 through 2? | Compare **Other role** and **Higher layer**. Each fails just the direct write check at step 7. |

In **Receiver writes**, `saga` still passes **Retry** at step 7 but fails
both write checks. The walkthrough supplies a common writer to **One** and
**Write**. It keeps the retry receiver separate from the write coordinator.
No fixture establishes an actual handoff, a completed retry or a preferred design.

**Read disputed rows even when a value is false.** At step 7 the disputed
coordinator leaves **Retry** unknown (`?*`). At step 8 the cutoff alone makes
it false (`N*`). The dispute remains in both traces. Use `--json` for the
exact inputs, evidence, unknown fields, explanations and document identities.
The [walkthrough](tools/retry_roles.py) checks the canonical fixture digests
before showing any rows. Revisit the scenarios and [tests](tests/test_retry_roles.py)
if those fixtures change. No result is qualified.

The separate [availability comparison](fixtures/compare-availability/knowledge.json)
asks whether `reconciler` recorded more available minutes for `dispatch` across
matched 60-minute windows. **Missing pair** sets `observedPair` to false.
The required numeric inputs are placeholders. The rule returns false and the
effect stays unknown. Even the synthetic increase from 51 to 57 minutes has
no evidence linking it to either design. Structure alone supplies no
observations of availability or reliability.

## Did the same attempt reach the writer?

[Follow a retry through one attempt](tools/handoff.md) using a synthetic
event log. Swap the job or attempt on the final write. The role checks
still pass, but the log no longer matches. Compare direct and delegated
coordination and distinguish an incomplete log from a second write.

## Evidence and limitations

Original pattern descriptions, architecture records and reference designs should expose assumptions and alternatives. A structural choice alone cannot establish reliability.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Software Design Index contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
