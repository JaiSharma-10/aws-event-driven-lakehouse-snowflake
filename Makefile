.PHONY: setup lint test
setup:
	python -m pip install -r requirements-dev.txt
	pre-commit install
lint:
	pre-commit run --all-files
test:
	python -m pytest -q
