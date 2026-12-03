import { SumBreakdown } from "@/components/SumBreakdown";
import { OUTCOME, outcomeOf } from "@/labels";
import { cn } from "@/lib/ui";
import type { Claim, Evidence } from "@/types";

interface Props {
  claim: Claim;
  index: number;
  claims: Claim[];
  citedEvidence: Evidence | null;
}

/** Uma frase por vez: o veredito à esquerda, de onde veio o número à direita. */
export function SentenceStep({ claim, index, claims, citedEvidence }: Props) {
  const outcome = outcomeOf(claim);
  const style = OUTCOME[outcome];

  return (
    <section className="px-6 py-8">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-[12px] tracking-[0.16em] text-steel uppercase">
          Frase {index + 1} de {claims.length} · espaço para avançar
        </p>
        <p className="text-[13px] text-steel">
          o modelo escreveu {claims.length}{" "}
          {claims.length === 1 ? "afirmação" : "afirmações"}
        </p>
      </div>

      <blockquote className="mt-4 max-w-3xl text-[20px] leading-[1.55]">
        “{claim.text}”
      </blockquote>

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <div className={cn("border-l-4 bg-white p-4", style.accent)}>
          <p className={cn("text-[13px] font-bold tracking-[0.08em] uppercase", style.accent)}>
            {style.label}
          </p>
          <p className="mt-2 text-[14px] text-ink">{style.meaning}</p>
          <p className="mt-2 text-[13px] text-steel">{claim.rationale}</p>
          {claim.safety_downgrade && (
            <p className="mt-2 border-l-2 border-unverified pl-2 text-[13px] text-unverified">
              Regra de segurança: {claim.safety_downgrade}
            </p>
          )}
          {outcome === "contradiz" && (
            <p className="mt-3 text-[13px] font-semibold text-blocked">
              Esta frase não sai na resposta. Ela continua registrada na trilha.
            </p>
          )}
        </div>

        <div className="border border-rule bg-white p-4">
          {claim.derivation ? (
            <>
              <p className="text-[12px] tracking-[0.1em] text-steel uppercase">
                De onde veio esse número
              </p>
              <SumBreakdown derivation={claim.derivation} />
            </>
          ) : citedEvidence ? (
            <>
              <p className="text-[12px] tracking-[0.1em] text-steel uppercase">
                Evidência que decidiu esta frase
              </p>
              <p className="mt-2 font-mono text-[13px] break-words">{citedEvidence.span_text}</p>
              <p className="mt-1 text-[13px] text-steel">
                {citedEvidence.source_name}
                {citedEvidence.kind === "literal" &&
                  ` · posição ${citedEvidence.span_start}–${citedEvidence.span_end}`}
              </p>
            </>
          ) : (
            <>
              <p className="text-[12px] tracking-[0.1em] text-steel uppercase">
                {outcome === "confere"
                  ? "Evidência não detalhada nesta execução"
                  : "Nenhuma evidência sustentou esta frase"}
              </p>
              <p className="mt-2 text-[14px] text-steel">
                {outcome === "nao-verificavel" &&
                  "A frase não afirma valor algum, então não havia o que conferir contra a fonte."}
                {outcome === "sem-apoio" &&
                  "O valor afirmado não foi encontrado na evidência recuperada."}
                {outcome === "contradiz" &&
                  "A evidência registra outro valor para o que a frase afirma."}
                {outcome === "confere" &&
                  "O veredito foi favorável, mas esta execução não registrou qual unidade o sustentou — é o caso do exemplo simulado, que existe para demonstrar a política de decisão."}
              </p>
            </>
          )}
        </div>
      </div>

      <ol className="mt-6 flex gap-1" aria-label="Progresso das frases">
        {claims.map((item, position) => {
          const itemStyle = OUTCOME[outcomeOf(item)];
          const seen = position <= index;
          return (
            <li
              key={item.claim_id}
              aria-current={position === index ? "step" : undefined}
              className={cn(
                "h-[6px] flex-1",
                position === index && "bg-ink",
                position !== index && seen && itemStyle.tint,
                !seen && "bg-rule",
              )}
            />
          );
        })}
      </ol>
    </section>
  );
}
