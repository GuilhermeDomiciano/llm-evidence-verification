import type { Run } from "@/types";

export async function loadRecordedRun(name: string): Promise<Run> {
  const response = await fetch(`${import.meta.env.BASE_URL}runs/${name}.json`);
  if (!response.ok) {
    throw new Error(`execução gravada não encontrada: ${name}`);
  }
  return (await response.json()) as Run;
}

export async function requestLiveRun(question: string, endpoint: string): Promise<Run> {
  const response = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k: 5 }),
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error ?? "o servidor local não respondeu");
  }
  return payload as Run;
}
