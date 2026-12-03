.PHONY: studio notebook

# --allow-blocking: scraping nodes run the browser (Crawl4AI) in its own event loop, and
# Crawl4AI does blocking file I/O there, which the dev server's checker would reject.
studio: ## Start LangGraph Studio for the graphs in langgraph.json (http://127.0.0.1:2024)
	uv run langgraph dev --allow-blocking

notebook: ## Open the marimo notebook for querying every workflow's data (notebooks/explore.py)
	uv run marimo edit notebooks/explore.py
