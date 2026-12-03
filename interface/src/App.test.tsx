import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import metrics from "../public/metrics/metrics.json";

describe("App", () => {
  it("opens on the question, with shortcuts the corpus can answer", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(JSON.stringify(metrics), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          }),
      ),
    );

    render(<App />);

    expect(
      await screen.findByRole("heading", { name: /internações obstétricas em palmas/i }),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: /total de 2008/i })).toBeVisible();
    expect(screen.getByRole("button", { name: /deve recusar/i })).toBeVisible();
    expect(screen.getByRole("button", { name: /números medidos/i })).toBeVisible();
  });
});
