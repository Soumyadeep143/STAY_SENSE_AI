```makefile id="p9m3gx"
# Makefile

install:
	cd backend && pip install -r requirements.txt

run:
	cd backend && uvicorn app.main:app --reload

preprocess:
	python backend/scripts/preprocess.py

embeddings:
	python backend/scripts/build_embeddings.py

ingest:
	python backend/scripts/ingest_data.py

pipeline: preprocess embeddings ingest

test:
	pytest backend/tests

docker-build:
	docker-compose build

docker-run:
	docker-compose up

clean:
	find . -type f -name "*.pyc" -delete