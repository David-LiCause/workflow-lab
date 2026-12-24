.PHONY: studio notebook app conformance-test interface

# API on :8000 (run from the workspace root, so workflow data paths resolve) and the web app on
# :5173, which proxies /api to it. Ctrl-C stops both. First time: npm --prefix apps/web install
app: ## Start the workflow-lab app (http://127.0.0.1:5173)
	@trap 'kill 0' EXIT; \
	uv run fastapi dev apps/api/src/workflow_lab_api/main.py --port 8000 & \
	npm --prefix apps/web run dev & \
	wait

# --allow-blocking: scraping nodes run the browser (Crawl4AI) in its own event loop, and
# Crawl4AI does blocking file I/O there, which the dev server's checker would reject.
studio: ## Start LangGraph Studio for the graphs in langgraph.json (http://127.0.0.1:2024)
	uv run langgraph dev --allow-blocking

notebook: ## Open the marimo notebook for querying every workflow's data (dev/notebooks/explore.py)
	uv run marimo edit dev/notebooks/explore.py

conformance-test: ## Check every component, client and workflow against the standards (standards/conformance-tests)
	uv run pytest standards/conformance-tests -q --tb=line

interface: ## Write the Interface section of every client, component and workflow README
	uv run python standards/conformance-tests/client_interface.py
	uv run python standards/conformance-tests/component_interface.py
	uv run python standards/conformance-tests/workflow_interface.py
