# Clients

A client wraps a resource that holds state across calls: an LLM, a database connection, a file
store, a browser. Clients are not components. Components take them as keyword-only parameters;
workflows build them once and pass them in.

```python
llm = ClaudeLLM("claude-sonnet-5-5")  # built once, e.g. in the workflow's Context
result = text_to_structured_data(TextToStructuredDataInput(text=page), llm=llm)
```

## Rules

- **A Protocol, a real implementation and a fake.** Components are typed against the Protocol
  (`llm: LLM`), never the implementation. The fake runs in unit tests with no network or keys, e.g.
  `MockLLM`.
- **Thin.** A client talks to its resource and nothing else. Logic that turns inputs into outputs
  belongs in a component.
- **Configured at construction.** Credentials, URLs and settings are passed in or read from env
  vars when the client is built, never per call.
- **Plain Python.** Clients never import `langgraph`.
- Clients live in `packages/workflow-lab/src/workflow_lab/<client>/`, e.g. `workflow_lab/llm/`.
