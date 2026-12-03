import type { Claim } from "./types";

/**
 * Quatro situações na tela, três decisões no sistema.
 *
 * A política decide entre verificado, não verificado e bloqueado. Mas "conferi e
 * não achei apoio" e "não havia valor nenhum para conferir" são coisas
 * diferentes, e mostrar as duas com o mesmo rótulo faz uma recusa honesta do
 * modelo parecer verificada.
 */
export type Outcome = "confere" | "sem-apoio" | "nao-verificavel" | "contradiz";

export interface OutcomeStyle {
  label: string;
  meaning: string;
  /** Cor da borda e do texto do rótulo. */
  accent: string;
  /** Fundo usado em legenda e barra de progresso. */
  tint: string;
  /** Como a frase é marcada dentro do texto da resposta. */
  mark: string;
}

export const OUTCOME: Record<Outcome, OutcomeStyle> = {
  confere: {
    label: "confere com a fonte",
    meaning: "todo valor que a frase afirma existe na evidência",
    accent: "text-verified border-verified",
    tint: "bg-verified-soft",
    mark: "bg-verified-soft px-[3px]",
  },
  "sem-apoio": {
    label: "sem apoio na evidência",
    meaning: "a frase afirma um valor que a evidência recuperada não confirma",
    accent: "text-unverified border-unverified",
    tint: "bg-unverified-soft",
    mark: "bg-unverified-soft px-[3px]",
  },
  "nao-verificavel": {
    label: "não verificável",
    meaning: "a frase não afirma valor nenhum, então não há o que conferir",
    accent: "text-steel border-steel",
    tint: "bg-steel/30",
    // Sem preenchimento: a frase não foi conferida, e pintá-la a colocaria no
    // mesmo plano visual das que foram.
    mark: "border-b border-dashed border-steel",
  },
  contradiz: {
    label: "a evidência diz outro valor",
    meaning: "a frase contradiz a fonte e por isso não sai na resposta",
    accent: "text-blocked border-blocked",
    tint: "bg-blocked-soft",
    mark: "bg-blocked-soft px-[3px]",
  },
};

export function outcomeOf(claim: Claim): Outcome {
  if (claim.decision === "blocked") return "contradiz";
  if (claim.decision === "verified") return "confere";
  return claim.checkable === false ? "nao-verificavel" : "sem-apoio";
}


export interface Tally {
  measured: number;
  measuredConfirmed: number;
  notMeasured: number;
  removed: number;
}

/**
 * O placar que importa: entre as frases que afirmam medida, quantas conferem.
 *
 * Contar verificadas sobre o total engana, porque frase que comenta a resposta
 * nunca teve valor para conferir e nunca poderia sair verde.
 */
export function tally(claims: Claim[]): Tally {
  const measured = claims.filter((claim) => claim.checkable !== false);
  return {
    measured: measured.length,
    measuredConfirmed: measured.filter((claim) => claim.decision === "verified").length,
    notMeasured: claims.length - measured.length,
    removed: claims.filter((claim) => claim.decision === "blocked").length,
  };
}
