.PHONY: run test docker-build

run:
	uvicorn api.main:app --reload

test:
	pytest -q

docker-build:
	docker build -t agriledger-mvp .
.PHONY: e2b

e2b:
	python scripts/e2b_hello.py
