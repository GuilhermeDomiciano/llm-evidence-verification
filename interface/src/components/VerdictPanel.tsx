import { useState } from "react";
import { OUTCOME, outcomeOf, tally, type Outcome } from "@/labels";
import { cn } from "@/lib/ui";
import type { Run } from "@/types";

const ORDER: Outcome[] = ["confere", "sem-apoio", "nao-verificavel", "contradiz"];

export function VerdictPanel({ run }: { run: Run }) {
  const [openId, setOpenId] = useState<string | null>(null);
  const removed = run.claims.filter((claim) => claim.decision === "blocked");
  const score = tally(run.claims);

  return (
    <section className="px-6 py-8">
      <h2 className="font-display text-2xl">O que saiu para o leitor</h2>

      <p className="mt-2 max-w-3xl text-[15px]">
        Das {run.claims.length} {run.claims.length === 1 ? "frase" : "frases"},{" "}
        <strong>
          {score.measured} {score.measured === 1 ? "afirma" : "afirmam"} valor medido
        </strong>{" "}
        — e {score.measuredConfirmed === score.measured ? "todas conferem" : `${score.measuredConfirmed} confere${score.measuredConfirmed === 1 ? "" : "m"}`}{" "}
        com a fonte.
        {score.notMeasured > 0 && (
          <>
            {" "}
            {score.notMeasured === 1 ? "A outra comenta" : `As outras ${score.notMeasured} comentam`}{" "}
            a resposta e não afirma{score.notMeasured === 1 ? "" : "m"} medida, então não há o que
            conferir.
          </>
        )}
        {score.removed > 0 && (
          <>
            {" "}
            <span className="text-blocked">
              {score.removed === 1
                ? "1 frase foi retirada por contradizer a fonte."
                : `${score.removed} frases foram retiradas por contradizer a fonte.`}
            </span>
          </>
        )}
      </p>

      <div className="mt-4 border border-rule bg-white p-4 text-[16px] leading-[1.95]">
        {run.claims.map((claim) => {
          const outcome = outcomeOf(claim);
          if (outcome === "contradiz") return null;
          return (
            <span key={claim.claim_id}>
              <span className={OUTCOME[outcome].mark}>{claim.text}</span>
              {outcome !== "confere" && (
                <span
                  className={cn(
                    "ml-1 border px-[4px] align-[2px] text-[11px] tracking-[0.04em]",
                    OUTCOME[outcome].accent,
                  )}
                >
                  {OUTCOME[outcome].label}
                </span>
              )}{" "}
            </span>
          );
        })}

        {removed.map((claim) => {
          const open = openId === claim.claim_id;
          return (
            <span key={claim.claim_id}>
              <button
                type="button"
                onClick={() => setOpenId(open ? null : claim.claim_id)}
                className="mx-[2px] bg-ink px-2 py-[2px] text-[13px] text-paper"
              >
                {removed.length === 1 ? "1 frase removida" : `${removed.length} frases removidas`} ⓘ
              </button>
              {open && (
                <span className="mt-2 mb-1 block border border-blocked bg-blocked-soft p-3 text-[14px]">
                  <span className="block text-[12px] font-semibold text-blocked">
                    Retirada da resposta
                  </span>
                  <span className="mt-1 block">{claim.text}</span>
                  <span className="mt-1 block text-[13px] text-steel">{claim.rationale}</span>
                  <span className="mt-1 block text-[12px] text-steel">
                    Nada é escondido: a frase continua na trilha de auditoria.
                  </span>
                </span>
              )}
            </span>
          );
        })}
      </div>

      <div className="mt-5 grid gap-2 sm:grid-cols-2">
        {ORDER.map((outcome) => {
          const style = OUTCOME[outcome];
          const count = run.claims.filter((claim) => outcomeOf(claim) === outcome).length;
          return (
            <div
              key={outcome}
              className={cn("border-l-[3px] bg-white px-3 py-2 text-[13px]", style.accent)}
            >
              <span className="font-semibold text-ink">{style.label}</span>
              <span className="text-steel"> — {style.meaning}</span>
              <span className="mt-1 block text-[12px] text-steel">
                {count} {count === 1 ? "frase" : "frases"} nesta execução
              </span>
            </div>
          );
        })}
      </div>

      <aside className="mt-5 border border-unverified bg-unverified-soft/40 p-4 text-[14px]">
        <p className="font-semibold">O que este sistema não garante</p>
        <p className="mt-1">
          Que a resposta seja pertinente à pergunta. Ele confere valor contra fonte — não julga se
          a frase responde o que foi perguntado, e não entende negação. As duas coisas exigiriam um
          verificador de linguagem, e os dois candidatos avaliados reprovaram neste corpus.
        </p>
      </aside>
    </section>
  );
}
