// Run one example at a time. Use the candidate digest from manifest.json
// to select one revision if several drafts of a case are loaded.

// Overall appeal results in exports using explicit disposition roles.
MATCH (result:OverallDisposition)
RETURN result.caseId AS case, result.candidateDigest AS revision,
       result.outcome AS outcome, result.description AS disposition;

// Scoped parts of an appeal result.
MATCH p = (:DispositionComponent)-[:partOfDisposition]->(:OverallDisposition)
RETURN p;

// What was reversed, and where is that relationship supported?
MATCH (appeal:Determination)-[r:reverses]->(trial:Determination)
OPTIONAL MATCH (passage:SourceReference)
WHERE passage.graphId IN r.evidenceGraphIds
RETURN r.caseId AS case, r.candidateDigest AS revision, appeal.description AS appeal,
       trial.description AS trial, collect(passage.physicalPages) AS pdfPages;

// Find uses of an authority, including the narrower predicate reliesOnAuthority.
// For exact-only matching add AND type(r) = 'citesAuthority'.
MATCH (step:ReasoningStep)-[r]->(authority:LegalAuthority)
WHERE 'citesAuthority' IN r.queryPredicates
RETURN r.caseId AS case, r.candidateDigest AS revision, type(r) AS storedPredicate,
       step.description AS reasoning, authority.name AS authority;

// Browse narrower signatures in the pinned registry.
MATCH (:RegistrySnapshot {name: 'relationships'})-[:HAS_SIGNATURE]->
      (broad:PredicateSignature {predicate: 'citesAuthority'})
MATCH (narrow:PredicateSignature)-[:NARROWER_THAN*1..]->(broad)
RETURN DISTINCT narrow.predicate, narrow.sourceType, narrow.targetType, narrow.definition;

// Search rule wording, then follow the rule to case reasoning.
// To restrict the search to published rule revisions, add WHERE rule:CanonicalRule after WITH.
CALL db.index.fulltext.queryNodes('legal_ir_rule_text', 'retaliation') YIELD node, score
OPTIONAL MATCH (owner:LegalRule)-[:HAS_CONDITION|HAS_FORMULATION]->(node)
WITH coalesce(owner, node) AS rule, node, score
OPTIONAL MATCH (step:ReasoningStep)-[use:appliesRule]->(rule)
RETURN rule.description AS rule, rule.canonicalId AS canonicalId, rule.canonicalRevision AS ruleRevision,
       coalesce(node.wording, node.description) AS matchedWording,
       use.caseId AS case, use.candidateDigest AS candidateRevision, step.description AS reasoning, score
ORDER BY score DESC;

// Look up an authority by the normalized spelling of a citation alias.
MATCH (authority:LegalAuthority)-[:HAS_CITATION_ALIAS]->(alias:CitationAlias {normalized: 'code civ proc 425 16'})
RETURN authority.name, alias.literal, authority.jurisdictionLabel, authority.canonicalRevision;
