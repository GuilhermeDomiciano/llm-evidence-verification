export type Decision = "verified" | "unverified" | "blocked";
export type Verdict = "supported" | "neutral" | "contradicted";

export interface DerivationInput {
  context_id: string;
  span_text: string;
  span_start: number;
  span_end: number;
  context_sha256: string;
}

export interface Derivation {
  formula: string;
  value: string;
  inputs: DerivationInput[];
}

export interface Evidence {
  unit_id: string;
  source_name: string;
  group: "tabular" | "prose";
  score: number;
  span_text: string;
  kind: "literal" | "derived";
  span_start?: number;
  span_end?: number;
  formula?: string;
}

export interface Claim {
  claim_id: string;
  text: string;
  verdict: Verdict;
  decision: Decision;
  rationale: string;
  consulted_unit_ids: string[];
  /** A unidade que sustentou o veredito. Consultar não é citar. */
  cited_unit_id?: string | null;
  /** Havia valor para conferir? Falso numa frase que não afirma número algum. */
  checkable?: boolean;
  derivation?: Derivation;
  safety_downgrade?: string;
  span_start?: number;
  span_end?: number;
  context_sha256?: string;
}

export interface AuditEvent {
  event_type: string;
  event_hash: string;
  previous_hash: string;
}

export interface AuditInfo {
  path: string;
  event_count: number;
  chain_verified: boolean;
  events: AuditEvent[];
}

export interface Run {
  run_id: string;
  source: "recorded" | "live";
  question: string;
  effective_query: string[];
  quota: Record<string, number>;
  generator: string;
  corpus: {
    corpus_id: string;
    literal_count: number | null;
    derived_count: number | null;
    sources: { name: string; sha256: string }[];
  };
  evidences: Evidence[];
  raw_answer: string;
  claims: Claim[];
  governed_answer: string;
  counts: Record<Decision, number>;
  audit: AuditInfo;
}
