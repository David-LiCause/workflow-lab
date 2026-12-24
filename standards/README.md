# standards

Manually curated patterns for this repo. New work follows them; conformance tests check that it
does. This folder will be a protected path: AI works within these patterns but doesn't change them.
See [`project-docs/standards-plan.md`](../project-docs/standards-plan.md) for the plan.

```
docs/               # written standards: what each kind of thing must have
templates/          # starter files new work is created from (component/, client/, workflow/)
conformance-tests/  # checks that components, clients and workflows follow the standards:
                    # `make conformance-test`; also generates each README's Interface section
```

| Doc | Covers |
| --- | --- |
| [`docs/component.md`](docs/component.md) | How components are organized: rules, interface, layout, README, dependencies |
| [`docs/client.md`](docs/client.md) | Clients: shared connections to outside systems (database, storage, LLM): rules, interface, layout, README, tests |
| [`docs/workflow.md`](docs/workflow.md) | Workflows: LangGraph graphs built from components: rules, interface, layout, README, tests and evals |
| [`docs/testing.md`](docs/testing.md) | Unit tests, integration tests and evals: when each applies, and the rules for each |

| Script | Does |
| --- | --- |
| [`conformance-tests/component_interface.py`](conformance-tests/component_interface.py) | Checks a component's entry point and writes its README Interface section: `uv run python standards/conformance-tests/component_interface.py` |
| [`conformance-tests/client_interface.py`](conformance-tests/client_interface.py) | Checks a client's class and writes its README Interface section: `uv run python standards/conformance-tests/client_interface.py` |
| [`conformance-tests/workflow_interface.py`](conformance-tests/workflow_interface.py) | Checks a workflow project's `Context`, graphs and tables, and writes its README Interface section: `uv run python standards/conformance-tests/workflow_interface.py`. Set `WORKFLOW_ROOT` to check another repo's workflows ([`docs/workflow.md`](docs/workflow.md)) |
