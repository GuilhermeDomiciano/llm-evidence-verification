import { describe, expect, it } from "vitest";
import { cn } from "./ui";

describe("cn", () => {
  it("joins classes and drops falsy ones", () => {
    expect(cn("a", false && "b", "c")).toBe("a c");
  });

  it("lets the later tailwind class win", () => {
    expect(cn("px-2", "px-4")).toBe("px-4");
  });
});
