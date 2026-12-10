# standards

Manually curated patterns for this repo. New work follows them; conformance tests check that it
does. This folder will be a protected path: AI works within these patterns but doesn't change them.
See [`project-docs/standards-plan.md`](../project-docs/standards-plan.md) for the plan.

```
docs/               # written standards: what each kind of thing must have
templates/          # starter files new work is created from (component/ built; others to come)
conformance-tests/  # checks that components follow the standards: `make conformance-test`
```

| Doc | Covers |
| --- | --- |
| [`docs/component.md`](docs/component.md) | How components are organized: rules, layout, README, dependencies |
| [`docs/testing.md`](docs/testing.md) | Unit tests, integration tests and evals: when each applies, and the rules for each |
