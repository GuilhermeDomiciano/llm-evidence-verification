import { EvidenceItem } from "@/components/EvidenceItem";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/ui";
import type { Run } from "@/types";

/**
 * O detalhe técnico que o orientador pode pedir: fontes com hash, evidência
 * recuperada com posição, e a trilha encadeada. Fora da tela principal por
 * decisão — ele responde perguntas, não conduz a demonstração.
 */
export function InspectPanel({ run, onClose }: { run: Run; onClose: () => void }) {
  return (
    <aside
      aria-label="Inspeção técnica"
      className="fixed inset-y-0 right-0 z-10 w-full max-w-xl overflow-y-auto border-l border-rule bg-paper shadow-xl"
    >
      <header className="flex items-center justify-between border-b border-rule bg-panel px-4 py-3">
        <div>
          <p className="text-[11px] tracking-[0.14em] text-steel uppercase">Inspeção</p>
          <p className="font-display text-lg leading-tight">Execução {run.run_id}</p>
        </div>
        <Button onClick={onClose}>fechar (esc)</Button>
      </header>

      <div className="space-y-6 px-4 py-5">
        <section>
          <h3 className="text-[13px] tracking-[0.12em] text-steel uppercase">
            Pergunta e busca
          </h3>
          <p className="mt-2 text-[14px]">{run.question}</p>
          <p className="mt-1 text-[13px] text-steel">
            termos usados na busca:{" "}
            <span className="font-mono">{run.effective_query.join(" · ")}</span>
          </p>
          <p className="mt-1 text-[13px] text-steel">
            vagas reservadas:{" "}
            {Object.entries(run.quota)
              .map(([group, slots]) => `${slots} para ${group === "tabular" ? "dado" : "documentação"}`)
              .join(" e ")}
          </p>
          <p className="mt-1 text-[13px] text-steel">
            resposta escrita por <span className="font-mono">{run.generator}</span>
          </p>
        </section>

        <section>
          <h3 className="text-[13px] tracking-[0.12em] text-steel uppercase">
            Fontes conferidas
          </h3>
          <ul className="mt-2 space-y-2">
            {run.corpus.sources.map((source) => (
              <li key={source.name} className="border border-rule bg-white p-3">
                <p className="text-[14px]">{source.name}</p>
                <p className="mt-1 font-mono text-[11px] break-all text-steel">{source.sha256}</p>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-[13px] text-steel">
            {run.corpus.literal_count} trechos literais e {run.corpus.derived_count} valores
            calculáveis foram indexados.
          </p>
        </section>

        <section>
          <h3 className="text-[13px] tracking-[0.12em] text-steel uppercase">
            Evidência recuperada
          </h3>
          <ul className="mt-2 space-y-2">
            {run.evidences.map((evidence) => (
              <li key={evidence.unit_id} className="contents">
                <EvidenceItem evidence={evidence} />
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h3 className="text-[13px] tracking-[0.12em] text-steel uppercase">
            Trilha de auditoria
          </h3>
          <p className="mt-2 text-[14px]">
            {run.audit.event_count} eventos encadeados por assinatura.
          </p>
          <p
            className={cn(
              "mt-1 text-[14px] font-semibold",
              run.audit.chain_verified ? "text-verified" : "text-blocked",
            )}
          >
            {run.audit.chain_verified
              ? "✓ nada foi alterado depois da execução"
              : "✕ a trilha foi alterada depois da execução"}
          </p>
          <ol className="mt-2 space-y-1">
            {run.audit.events.map((event, index) => (
              <li key={`${event.event_hash}-${index}`} className="font-mono text-[11px]">
                <span className="text-steel">{String(index + 1).padStart(2, "0")}</span>{" "}
                {event.event_type}{" "}
                <span className="text-steel">{event.event_hash.slice(0, 12)}…</span>
              </li>
            ))}
          </ol>
          <p className="mt-2 font-mono text-[11px] break-all text-steel">{run.audit.path}</p>
        </section>
      </div>
    </aside>
  );
}
