# Tools

Two programs used by the pipeline. Java 21+ is needed.

## ROBOT

Runs the HermiT reasoner on the ontology and measures it.

1. Download `robot.jar` from
   https://github.com/ontodev/robot/releases/download/v1.9.11/robot.jar
2. Save it as `tools/robot.jar`.

`scripts/run_ontology_pipeline.py` and `scripts/run_validation_pipeline.py`
run it.

## DPV

The validation pipeline reads DPV 2.3 (core, GDPR and AI Act) from
https://w3c-cg.github.io/dpv/2.3/. It needs an internet connection.

## Fuseki

Server that stores the graphs and answers SPARQL queries.

1. Download Apache Jena Fuseki from
   https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-6.2.0.zip
2. Unpack it into `tools/apache-jena-fuseki-6.2.0`.

Turn it on with `python scripts/run_fuseki.py` and keep that terminal open,
Ctrl+C turns it off. It keeps the graphs in memory and loads them from `data/`
when it is turned on. Its web page is http://localhost:3030.
