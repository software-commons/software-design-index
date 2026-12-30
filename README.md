# Software Design Index

Compare ways to organize software responsibilities, state and dependencies.

The [adopted review process](ADOPTION.md) includes executable, synthetic examples for allow-write, route-retry, retain-single-writer, compare-availability. The charter below describes intended coverage. Scientific review, qualification and distribution remain open.

## Intended coverage

Architectural and design patterns, component roles, interfaces between roles, constraints and tradeoffs.

Algorithm bounds, team procedures and claims about a particular installation are outside scope.

## Illustrative questions

- Which component coordinates a retry after a partial update?
- Where does a layered design allow state to change?

## Evidence and limitations

Original pattern descriptions, architecture records and reference designs should expose assumptions and alternatives. A structural choice alone cannot establish reliability.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Software Design Index contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
