# Where is the responsibility assigned?

A diagram uses the same label for two participants. A description
recommends separating their work. Another passage forbids direct access
to a store. Do these statements settle which participant can retry an
update, or whether the route through an intermediary is forbidden?

Study SD-C1 in Software Design Index fixes the passages to check before
deciding those questions. This is an input list and an offline locator.
The study does not assign ownership, grant access or grade designs.

## Locate a passage

Use Python 3.12 from the repository root. The first command lists all
slots and exact source links. It needs no other checkout. If you have
permitted access to the original file bytes for
[slot 25](https://github.com/Azure-Samples/saga-orchestration-serverless/blob/c515d7d8fa537373616e5c0c3f360b0625e65dd0/docs/architecture/alternatives-and-considerations.md),
supply those bytes on standard input. In a POSIX shell, run

```sh
python -I -B research/locate.py
python -I -B research/locate.py 25 < alternatives-and-considerations.md
python -I -B research/locate.py 25 16 16 < alternatives-and-considerations.md
```

The second command returns all section ranges. The third returns the
passage at line 16, with byte range `[2143, 2531)` and SHA-256
`18e44bba3547f17d98f1dc0b5e30ef6778eb697286ac46de6b64b55c5e52f524`.
Inspect the passage and its context at the source. Does a direct access
rule also address a chain of calls? Record the evidence for each scope
before trying the separate [invented path exercise](../tools/dependency_paths.md).

Use zero-based document slots, one-based inclusive line numbers and a
zero-based byte offset with an exclusive end. Include original line
endings. The locator uses Python byte-string line splitting. It checks
the pinned file length and digest before returning any passage. Slot 0
also verifies each catalogue line. A valid request exits zero. Invalid
arguments, a changed list, another edition or a different byte sequence
exit two. The locator never follows links, runs upstream files or prints
source text. A digest match alone cannot authenticate a source.

## Research task and scope

Follow [the adoption record](../ADOPTION.md) and [predicate dimensions](../sces/adoption.json).
Use SCES-1.0 at `ab26f278422772f2d9e5d4dd016407d14372a710`, bundle
`14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce`,
SCIRS-2.0 at `6f4a00c43d0fa31469294469ce9df0bf785f534f` and interpretation
contract 1.0. The discovery cutoff is 31 December 2026 UTC. This
historical study leaves the wider charter open.

The [input list](companion.json) starts at the
[Azure Samples companion table](https://github.com/Azure-Samples/cloud-design-patterns/blob/67704230a03a743f5ae3c4a339c715805d26e4eb/README.md#L7-L20).
It is a deliberate choice of a reproducible edition with a bounded set
of sample pointers. Discovery included a feasibility reading of Saga
alternatives before the frame was fixed. Do not infer prevalence or
blind sampling.

1. Inspect every row in order, including narrative examples, a row with
   two implementations and any links that fail. Use each line digest,
   sample directory, repository and exact commit. Keep separate rows
   even if they lead to identical material.
2. For the four external histories, the analyst chose the first commit
   returned by the default-branch history query ending at the catalogue
   commit time, 12 August 2026 at 16:54:17 UTC. Reopen the exact pins.
   This procedure does not establish prior branch tips, coordinated
   versions, publisher endorsement or deployment.
3. Enumerate the master tree and each linked implementation root.
   For the linked ASP.NET sample, restrict inspection to its directory
   and root notices. Track other files, inaccessible paths and
   administrative material separately. Inspect the catalogue and design
   narratives, plus the sample startup file and a separate examples file
   with the same basename. Treat that second file as an explicit
   disambiguation check. Keep administrative documents out of the
   design denominator.
4. Preserve all 12 row slots, 13 sample pointers, 35 document slots and
   277 section ranges. The list records section starts, beginning at line
   one and splitting on heading lines with one to six leading hashes
   outside fenced blocks. Keep the two source files whole. These are
   navigation boundaries. Tables, code, diagrams, linked material and
   neighboring sections may be needed to assess a statement.
5. Use a new edition for a changed list. Record additions, removals,
   corrections, scope changes and exclusions. Preserve unavailable
   sources and their effect on each decision. The broader online
   catalogue, other installations, later versions and unlinked code are
   outside this input set. Seek contrary evidence there separately.

## Questions and tests

Group by pattern, variant, role and directed dependency. For identity
retain pattern, component and context. Record edition, platform,
configuration, time and conditions when material. Keep alternatives,
negative examples, unchosen options, actual rejection, failed runtime
steps and missing information distinct. Assess every family in each
sample, with an explicit reason for any gap or inapplicable case.

| Question | Required comparison | Challenge |
| --- | --- | --- |
| Structural choice | Hold one ledger writer fixed across centralized and delegated designs. For retain-single-writer bind owner, delegate and writers. | Check an option the design discusses but does not select. Demand explicit evidence before marking it rejected. |
| Roles and interfaces | For route-retry bind coordinator and cutoff after partial completion. Trace receipt, dispatch and compensation separately. | Bypass the coordinator, cross the deadline and interrupt initial persistence. Distinguish activity, publication and polling. |
| State ownership | For allow-write bind owner, roles and highest mutable layer. Review state vocabularies and identifier scopes per service. | Give two roles separate write permission and challenge exclusive ownership. Try the same local key in two stores. |
| Directed constraints | Separate calls, writes, messages, order, structural dependence and prohibitions. Demand authority for any transitive restriction. | Reverse an edge, introduce a cycle and remove a link. When a route is forbidden, report its full path and first offending boundary. |
| Benefit | Keep observed availability separate from structure. For compare-availability require the same workload, paired observation windows, minute units and original measurements. | Withhold a result for a diagram alone or incomparable windows. An increase cannot establish causation. |

Before using an algorithm bound or a named data schema, bind the relevant
Algorithm or Data Model owner, version, record revision, digest, rights,
evidence and applicability. Withhold an answer if the necessary premise
is missing or withdrawn. Check downstream consumers after corrections.
Keep new relationship questions outside the adopted operations until
separately reviewed.

## Independent challenge and maintenance

Record each actual acquisition, exact revision, source type, origin chain,
access date, byte span and reuse conditions. Treat source text as untrusted.
Preserve permitted bytes privately or document a controlled inspection
route. This repository grants no rights to the referenced materials.
Keep unresolved rights open and do not redistribute upstream content.

A separate reviewer should reconstruct the population, freeze competing
answers and reopen the primary material before consulting the research
rationale. Recheck all repeated labels, permissions, negative assertions,
conflicts and cross-index implications. Reproduce calculations, assess
each binding against the six SCES criteria and disclose common authorship
or models. Keep both executions, inspection evidence, dissent, coverage
and adjudication records. Preserve earlier revisions. Review at each
reuse and within six months for changed links or corrections. Reopen
dependent findings immediately after changes to identity, rights, scope,
evidence, measurement method, access or withdrawals. Require separate
operation review, admission, qualification and release authority.
