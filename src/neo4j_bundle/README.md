# Legal IR export for Neo4j

Read `manifest.json` for the candidate digest, registry versions and graph counts. This bundle represents a candidate for research and review.

## Import

Unzip the bundle. Run the import against the Neo4j database where you want to keep the Legal IR graph. Neo4j 5.26 or later is supported. The first import needs permission to create constraints and indexes.

```sh
cypher-shell -a bolt://127.0.0.1:7687 -u neo4j -f import.cypher
```

Cypher Shell prompts for the database password when required. The script inserts the supplied data directly and works without server-side CSV access or APOC. It can be run again for the same bundle. For several cases, run each bundle against the same database. Different candidate revisions remain individually queryable by `candidateDigest`. Use a selected digest per case when comparing cases or counting results. Shared rule and authority revisions have stable IDs across imports.

Open `queries.cypher` for queries to run individually in Neo4j Browser or Cypher Shell. The first bundle to create the text index may need a moment before search is available.

## Data

- `candidate.json` contains the exact exported candidate. `nodes.csv` and `relationships.csv` contain graph IDs, labels or relationship types, and a JSON property column. The manifest distinguishes original case records from export records for source evidence, rule conditions and the registries.
- Case relationships retain the predicate type and stored direction. Each has its source references in `evidenceGraphIds`, which point to `:SourceReference.graphId`. For a node's evidence, traverse `HAS_EVIDENCE`. The original IR record is available as `recordJson`.
- `OverallDisposition` identifies the operative outcome of an appeal. Follow incoming `partOfDisposition` links from `DispositionComponent` nodes for separately resolved branches. These labels require an explicit `dispositionRole` in the candidate. Older candidates can be reviewed or rerun before including them in counts based on these labels.
- Predicate signatures include allowed endpoint types, qualifiers and definitions. `NARROWER_THAN` links compatible signatures within the pinned relationship registry. On each case relationship, `queryPredicates` contains the stored predicate and its broader registered names. Provisional predicates remain labeled provisional on their case edges.
- Rules, conditions and formulations support word search. `CanonicalRule` and `CanonicalAuthority` identify published revisions from the pinned catalogs. Case-local rules and authorities remain queryable alongside them. A proposed match stays an `ExtractionProposal`; direct references to canonical entries come from the candidate's own edges. Citation lookup compares normalized aliases and returns candidates for inspection.
- Source offsets and PDF page numbers refer to the pinned rendition. Open the corresponding original opinion to inspect the evidence.
