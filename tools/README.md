# Tools

Two programs used by the pipeline. Java 21+ is needed.

## ROBOT

Runs the HermiT reasoner on the ontology.

1. Download `robot.jar` from
   https://github.com/ontodev/robot/releases/download/v1.9.11/robot.jar
2. Save it as `tools/robot.jar`.

`scripts/run_ontology_pipeline.py` runs it.

## Fuseki

Server that stores the graphs and answers SPARQL queries.

1. Download Apache Jena Fuseki from
   https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-6.2.0.zip
2. Unpack it into `tools/apache-jena-fuseki-6.2.0`.

Start the server and keep it running. Start it from its own folder (commands for Windows):

```
cd tools\apache-jena-fuseki-6.2.0
fuseki-server.bat --update --loc=..\..\data\fuseki /data-law
```

The server runs until stopped with Ctrl+C, its web page is http://localhost:3030.
