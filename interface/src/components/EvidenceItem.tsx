import { cn } from "@/lib/ui";
import type { Evidence } from "@/types";

interface Props {
  evidence: Evidence;
  /** Sustentou o veredito da frase selecionada. */
  highlighted?: boolean;
  /** Foi consultada ao decidir a frase, mas não a sustentou. */
  consulted?: boolean;
  dimmed?: boolean;
}

export function EvidenceItem({
  evidence,
  highlighted = false,
  consulted = false,
  dimmed = false,
}: Props) {
  return (
    <li
      className={cn(
        "border bg-white p-3 transition-opacity",
        highlighted ? "border-verified border-2" : "border-rule",
        dimmed && "opacity-45",
      )}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="text-[13px]">
          {evidence.kind === "derived" ? "Valor calculado" : "Trecho do arquivo"}{" "}
          <span className="text-steel">
            · {evidence.source_name} · {evidence.group === "tabular" ? "dado" : "documentação"}
          </span>
        </span>
        {highlighted && (
          <span className="text-[12px] font-semibold text-verified">
            sustentou o veredito desta frase
          </span>
        )}
        {!highlighted && consulted && (
          <span className="text-[12px] text-steel">consultada, não sustentou</span>
        )}
      </div>

      <p className="mt-2 font-mono text-[13px] break-words">{evidence.span_text}</p>

      <p className="mt-1 text-[12px] text-steel">
        {evidence.kind === "derived" ? (
          <>
            regra: <span className="font-mono">{evidence.formula}</span>
          </>
        ) : (
          <>
            posição no arquivo {evidence.span_start}–{evidence.span_end}
          </>
        )}
      </p>
    </li>
  );
}
