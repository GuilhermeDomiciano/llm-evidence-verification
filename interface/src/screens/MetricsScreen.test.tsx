import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MetricsScreen } from "./MetricsScreen";
import metrics from "../../public/metrics/metrics.json";

describe("MetricsScreen", () => {
  it("shows what reproved, not only what passed", () => {
    render(<MetricsScreen metrics={metrics as never} />);

    expect(screen.getByText("hhem-2.1-open")).toBeVisible();
    expect(screen.getAllByText(/reprovado/i).length).toBeGreaterThan(0);
  });

  it("warns that the model rows came from an earlier pair set", () => {
    render(<MetricsScreen metrics={metrics as never} />);

    expect(screen.getByText(/não estritamente comparáveis/i)).toBeVisible();
  });

  it("reports the question that has no unit to retrieve", () => {
    render(<MetricsScreen metrics={metrics as never} />);

    expect(screen.getByText(/AGE-009/)).toBeVisible();
  });
});
