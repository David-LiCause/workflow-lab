# standards

Manually curated patterns for this repo. New work follows them; conformance tests check that it
does. This folder will be a protected path: AI works within these patterns but doesn't change them.
See [`project-docs/standards-plan.md`](../project-docs/standards-plan.md) for the plan.

```
docs/               # written standards: what each kind of thing must have
templates/          # starter files new work is created from (component/ built; others to come)
conformance-tests/  # checks that components follow the standards: `make conformance-test`;
                    # also generates each component README's Interface section
```

| Doc | Covers |
| --- | --- |
| [`docs/component.md`](docs/component.md) | How components are organized: rules, interface, layout, README, dependencies |
| [`docs/client.md`](docs/client.md) | Clients: the stateful resources (LLM, database, browser) components take as parameters |
| [`docs/testing.md`](docs/testing.md) | Unit tests, integration tests and evals: when each applies, and the rules for each |

| Script | Does |
| --- | --- |
| [`conformance-tests/component_interface.py`](conformance-tests/component_interface.py) | Checks a component's entry point and writes its README Interface section: `uv run python standards/conformance-tests/component_interface.py` |
