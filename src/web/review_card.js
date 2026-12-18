const aliRevision = "ceeb4641758565386f41bd448808374f86148e11d261580de18c17e1d1228cd2";
const aliCards = {
  "struck-formatting": {
    title: "Where does paragraph 63 belong?",
    question: "Should we leave the claim open until you can check the trial order?",
    target: ["candidate:ali_b331058:source_review", "p63_struck"],
    current: ["Keep the claim open", [["Trial ruling", "struck", "Paragraph 63"]]],
    alternative: ["Link to a verified claim", [["Trial ruling", "struck", "Paragraph 63"], ["Paragraph 63", "part of", "Claim identified in trial order"]]],
    effect: "A verified link would let you find paragraph 63 when you start from that claim. The opinion’s formatting establishes the strike, while the claim assignment still needs a source.",
  },
  "ali-scope": {
    title: "Which allegations did the Ali reversal cover?",
    question: "Do you need to look up what the court did with each challenged allegation separately?",
    target: ["stage3:ali_b331058:codex_pilot", "reverse_ali"],
    current: ["One ruling branch with evidence", [["Appellate reversal", "covers the group", "Challenged material in ¶¶ 26, 43, 44, 46, 80"]]],
    alternative: ["Individually addressable targets", [["Appellate reversal", "covers", "Challenged passage in ¶ 26"], ["Appellate reversal", "covers", "Challenged passage in ¶ 43"], ["Appellate reversal", "covers", "Other challenged passages"]]],
    effect: "Individual targets let you start from an allegation and find its ruling directly. Both options keep material already struck in ¶¶ 35 and 45 on a separate branch.",
  },
  "heilbron-context": {
    title: "How does the 805 report fit into Heilbron’s claim?",
    question: "Should you be able to click a claim element and go directly to the act alleged to support it?",
    target: ["stage3:ali_b331058:codex_pilot", "heil_context_step"],
    current: ["Read the distinction in the reasoning", [["Court’s reasoning", "discusses", "805 filing"], ["Court’s reasoning", "discusses", "Taheri peer review"]]],
    alternative: ["Connect each supported element to conduct", [["Reporting element", "alleged support", "805 filing"], ["Adverse-action element", "alleged support", "Alleged exclusion plan"], ["Retaliation claim", "context", "Taheri peer review"]]],
    effect: "Direct links let you compare which alleged acts support an element across cases. Use the link where the opinion supports it and leave unclear elements open.",
  },
  "contract-assumption": {
    title: "What did the court assume about the contracting communications?",
    question: "Should searches for court findings leave out the assumption the panel made for this analysis?",
    target: ["stage3:ali_b331058:codex_pilot", "heil_contract_step"],
    current: ["Record an assumption for argument", [["Court’s analysis", "assumes protection for argument", "Contracting communications"], ["Heilbron’s claim", "based on alleged conduct", "Exclusion plan"]]],
    alternative: ["Record protection as a finding", [["Court’s ruling", "finds protection", "Contracting communications"]]],
    effect: "The second graph would return this case in a search for decisions that held the speech was protected. The cited passage supports the assumption in the saved candidate.",
  },
  "teaching-basis": {
    title: "How should the two teaching allegations be grouped?",
    question: "Does one claim with two alleged acts capture what you want to study?",
    target: ["stage2:ali_b331058:codex_pilot", "teaching_claim"],
    current: ["One claim with two alleged acts", [["Teaching retaliation claim", "based on allegation", "Contract termination"], ["Teaching retaliation claim", "based on allegation", "Removal from schedule"]]],
    alternative: ["Use a separate claim for each act", [["Claim about the contract", "based on allegation", "Contract termination"], ["Claim about the schedule", "based on allegation", "Removal from schedule"]]],
    effect: "The choice changes how many claims count in a query. The saved candidate leaves open whether the two acts were jointly necessary.",
  },
  "fee-scope": {
    title: "How should the dismissal connect to the trial fee order?",
    question: "Would you need to find the dismissal by searching for the specific order under review?",
    target: ["stage3:ali_b331058:codex_pilot", "fee_dismiss"],
    current: ["Keep the order in the ruling’s explanation", [["Appellate ruling", "dismisses", "Trial fee-order appeal"]]],
    alternative: ["Add an order-under-review link", [["Appellate ruling", "dismisses", "Trial fee-order appeal"], ["Appellate ruling", "reviews this order", "Trial fee order"]]],
    effect: "A dedicated link would let you query which order was reviewed without confusing the jurisdictional dismissal with a ruling on the merits of the fee motion.",
  },
  "pending-extensions": {
    title: "Which new terms or links should other cases be able to use?",
    question: "Should future cases be able to use these same terms or identify each beneficiary of a shared costs award?",
    target: ["stage3:ali_b331058:codex_pilot", "costs_awarded"],
    current: ["Keep proposed categories and links in this candidate", [["One award of appellate costs", "proposed beneficiary link", "Each plaintiff"]]],
    alternative: ["Publish reviewed terms and links", [["One award of appellate costs", "approved beneficiary link", "Each plaintiff"], ["New case", "can reuse", "Reviewed registry entries"]]],
    effect: "You can review each proposed term and the beneficiary link independently. The link identifies recipients of one shared award and makes no claim about individual amounts.",
  },
};

export function reviewPresentation(report, finding) {
  const ali = report.artifact.digest === aliRevision ? aliCards[finding.id] : undefined;
  if (ali) return {...ali, recordId: ali.target.join("/object:")};
  return finding.presentation || {title: finding.title, question: finding.question};
}

export function reviewComparison(card, esc) {
  if (!card.current || !card.alternative) return "";
  const panel = ([title, rows], label, kind) => `
    <section class="review-diagram ${kind}"><p class="subtle">${label}</p><h3>${esc(title)}</h3>
      <ul>${rows.map(([from, relation, to]) => `<li><span>${esc(from)}</span>
        <span class="review-diagram-arrow"><small>${esc(relation)}</small><span aria-hidden="true">→</span></span>
        <span>${esc(to)}</span></li>`).join("")}</ul>
    </section>`;
  return `<div class="review-comparison">${panel(card.current, "Saved candidate", "current")}
    ${panel(card.alternative, "Option to consider", "alternative")}</div>
    ${card.effect ? `<p class="review-effect"><strong>What changes in a search?</strong> ${esc(card.effect)}</p>` : ""}`;
}
