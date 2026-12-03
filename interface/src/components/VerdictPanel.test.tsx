import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { VerdictPanel } from "./VerdictPanel";
import type { Run } from "@/types";
import bloqueio from "../../public/runs/bloqueio.json";

const run = bloqueio as unknown as Run;
const blocked = run.claims.find((claim) => claim.decision === "blocked")!;

describe("VerdictPanel", () => {
  it("keeps the contradicted sentence out of the answer", () => {
    render(<VerdictPanel run={run} />);

    expect(screen.queryByText(blocked.text)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /removida/i })).toBeVisible();
  });

  it("opens the removal on demand, so nothing is hidden", async () => {
    render(<VerdictPanel run={run} />);

    await userEvent.click(screen.getByRole("button", { name: /removida/i }));

    expect(screen.getByText(blocked.text)).toBeVisible();
    expect(screen.getByText(/continua na trilha de auditoria/i)).toBeVisible();
  });

  it("states plainly what the system does not guarantee", () => {
    render(<VerdictPanel run={run} />);

    expect(screen.getByText(/não garante/i)).toBeVisible();
    expect(screen.getByText(/pertinente à pergunta/i)).toBeVisible();
  });
});

describe("VerdictPanel, o placar", () => {
  it("reports how many sentences assert a measurement, not just how many are green", () => {
    render(<VerdictPanel run={run} />);

    expect(screen.getByText(/afirmam valor medido|afirma valor medido/i)).toBeVisible();
  });
});
