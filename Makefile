.PHONY: setup lint test
setup:
	pip install -r requirements-dev.txt
	pre-commit install
lint:
	pre-commit run --all-files
test:
	pytest -q
