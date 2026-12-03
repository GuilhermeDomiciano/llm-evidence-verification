import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SentenceStep } from "./SentenceStep";
import type { Claim, Run } from "@/types";
import derivado from "../../public/runs/derivado.json";

const run = derivado as unknown as Run;

describe("SentenceStep", () => {
  it("shows the arithmetic behind a derived value", () => {
    const claim = run.claims.find((item) => item.derivation)!;
    const cited = run.evidences.find((item) => item.unit_id === claim.cited_unit_id) ?? null;

    render(
      <SentenceStep claim={claim} index={0} claims={run.claims} citedEvidence={cited} />,
    );

    expect(screen.getByText(/não está escrito/i)).toBeVisible();
    expect(screen.getByText(/confira você mesmo/i)).toBeVisible();
    const sum = screen.getByText(
      (content) => content.includes("=") && content.includes(claim.derivation!.value),
    );
    expect(sum).toBeVisible();
  });

  it("says a sentence without values is not checkable rather than unverified", () => {
    const refusal: Claim = {
      claim_id: "c1",
      text: "Não é possível determinar isso com este corpus.",
      verdict: "neutral",
      decision: "unverified",
      rationale: "a frase não afirma valor nenhum: não há o que conferir",
      consulted_unit_ids: [],
      checkable: false,
    };

    render(<SentenceStep claim={refusal} index={0} claims={[refusal]} citedEvidence={null} />);

    expect(screen.getByText(/^não verificável$/i)).toBeVisible();
    expect(screen.queryByText(/^confere com a fonte$/i)).not.toBeInTheDocument();
  });

  it("states that a contradicted sentence will not reach the reader", () => {
    const blocked: Claim = {
      claim_id: "c2",
      text: "Em 2008 houve 4200 internações.",
      verdict: "contradicted",
      decision: "blocked",
      rationale: "valor ausente de toda fonte registrada",
      consulted_unit_ids: [],
      checkable: true,
    };

    render(<SentenceStep claim={blocked} index={0} claims={[blocked]} citedEvidence={null} />);

    expect(screen.getAllByText(/não sai na resposta/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/continua registrada na trilha/i)).toBeVisible();
  });
});

describe("SentenceStep, coerência do painel", () => {
  it("never claims the sentence lacks support when the verdict was favourable", () => {
    const verified: Claim = {
      claim_id: "c9",
      text: "A meta nacional é 95%.",
      verdict: "supported",
      decision: "verified",
      rationale: "veredito fixo do fake",
      consulted_unit_ids: [],
      checkable: true,
    };

    render(<SentenceStep claim={verified} index={0} claims={[verified]} citedEvidence={null} />);

    expect(screen.queryByText(/não foi encontrado na evidência/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/nenhuma evidência sustentou/i)).not.toBeInTheDocument();
  });
});
