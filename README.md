# Legal Opinion IR

Legal Opinion IR is a research tool for turning court opinions into case maps you can search and compare. It helps you ask questions such as **which conduct did the court find protected, and what did that finding mean for the claim?**

## What a case map shows

An appellate opinion can describe several claims, several trial court rulings, and different outcomes on appeal. The tool records those pieces separately and links them together. For example, an appellate ruling can link to the claim it resolves, the conduct behind that claim, and the court's reasons. Important records and links can point back to supporting passages in the opinion so a researcher can check the extraction.

## Example case map

In *Ali v. Dignity Health*, one trial court order led to different outcomes on appeal. The map lets you follow each outcome to the conduct at issue.

![Neo4j graph showing three gold ruling nodes, two blue claim nodes, and two green conduct nodes](docs/images/neo4j-ali-graph.jpg)

*Captured in Neo4j Browser. Gold nodes are rulings, blue nodes are claims, and green nodes are alleged conduct. The two appellate rulings link back to the same trial court order.*

A researcher can ask **what conduct did each appellate ruling reach?** This query walks from each ruling to the claim and then to the underlying conduct in an imported case graph.

```cypher
MATCH (ruling:Determination {caseId: 'ali_b331058'})
      -[:addresses]->(:ClaimForRelief)-[:basedOn]->(act:Occurrence)
WHERE ruling.outcome IN ['affirmed', 'reversed']
RETURN ruling.outcome AS outcome, act.description AS allegedConduct
ORDER BY outcome
```

![Neo4j Browser showing the Cypher query above a text table with affirmed and reversed results](docs/images/neo4j-ali-query.jpg)

*The result is a text table. The affirmed row describes the alleged exclusion of Heilbron from the trauma service. The reversed row describes the alleged efforts to initiate peer review and discipline against Ali.*

The same query pattern works across imported opinions by leaving out the case ID. The screenshots show one research example. Running the query requires an imported case graph.

## How it works

1. **Read the opinion.** The tool reads the text already embedded in the PDF and keeps track of where each passage appears. Scans without selectable text need a separate text-recognition step.
2. **Map the case.** An AI pass identifies the parties, alleged events, claims, and procedural history.
3. **Map the reasoning.** A second AI pass uses the opinion and the first pass to identify the court's rulings, the rules it applied, and the reasoning that connects them.
4. **Check and review.** The software checks whether the records link together correctly and whether cited passages can be located. A researcher can then check whether the extraction accurately represents what the court said.
5. **Explore the connections.** The result can be exported to Neo4j, a database that lets you search and visualize connections within and across cases.

## Project status

This is a recovered research prototype. The local workbench supports PDF import and text preview, and a fresh extraction completed both AI passes and passed the automated checks. The published repository contains the source, documentation, and synthetic test fixtures. Case PDFs, extraction outputs, and the research graph are stored separately.

## Run the local workbench

From the repository directory, run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-architecture.txt
.venv/bin/python src/app.py
```

Open <http://127.0.0.1:8765/> and choose **Import PDF**. Use `--port 8766` if the default port is in use. Press Control-C in Terminal to stop the workbench.

PDF import and preview run locally. A fresh AI extraction uses a separate command-line tool and requires OpenAI API access. Some screens in the workbench show examples of the research workflow.

## Project files

- [What the tool records](ontology/objects/) describes the people, events, claims, rules, and rulings that make up a case map.
- [Evidence and sources](ontology/provenance.md) explains how extracted information points back to passages in the opinion.
- [Extraction instructions](prompts/) and [review workflow](workflow/) describe the two AI passes and how their outputs are checked.
- [Source code](src/), [tests](tests/), and [Neo4j export guide](src/neo4j_bundle/README.md) cover the implementation and how to use exported case maps.

Run the offline regression tests from the repository directory:

```sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```
