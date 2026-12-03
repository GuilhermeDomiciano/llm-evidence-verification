import { useCallback, useEffect, useState } from "react";
import { InspectPanel } from "@/components/InspectPanel";
import { QuestionBar } from "@/components/QuestionBar";
import { SentenceStep } from "@/components/SentenceStep";
import { VerdictPanel } from "@/components/VerdictPanel";
import { Button } from "@/components/ui/button";
import type { Run } from "@/types";

type Phase = "ask" | "sentences" | "verdict";

interface Props {
  run: Run | null;
  busy: boolean;
  error: string | null;
  onAsk: (question: string) => void;
  onLoadRecorded: (name: string) => void;
}

export function DemoScreen({ run, busy, error, onAsk, onLoadRecorded }: Props) {
  const [phase, setPhase] = useState<Phase>("ask");
  const [index, setIndex] = useState(0);
  const [inspecting, setInspecting] = useState(false);

  const claims = run?.claims ?? [];

  const advance = useCallback(() => {
    if (phase === "ask" && run) {
      setPhase("sentences");
      setIndex(0);
      return;
    }
    if (phase === "sentences") {
      if (index < claims.length - 1) setIndex(index + 1);
      else setPhase("verdict");
    }
  }, [phase, run, index, claims.length]);

  const retreat = useCallback(() => {
    if (phase === "verdict") {
      setPhase("sentences");
      setIndex(Math.max(0, claims.length - 1));
      return;
    }
    if (phase === "sentences") {
      if (index > 0) setIndex(index - 1);
      else setPhase("ask");
    }
  }, [phase, index, claims.length]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const typing =
        event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement;
      if (event.key === "Escape") {
        setInspecting(false);
        return;
      }
      if (typing) return;
      if (event.key === "i" && run) {
        setInspecting((value) => !value);
        return;
      }
      if (event.key === " " || event.key === "ArrowRight") {
        event.preventDefault();
        advance();
        return;
      }
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        retreat();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [advance, retreat, run]);

  function ask(question: string) {
    setPhase("ask");
    setIndex(0);
    onAsk(question);
  }

  return (
    <div className="min-h-screen">
      {error && (
        <p className="border-b border-blocked bg-blocked-soft px-6 py-3 text-[14px] text-blocked">
          {error}
        </p>
      )}

      {phase === "ask" && <QuestionBar onAsk={ask} onLoadRecorded={onLoadRecorded} busy={busy} />}

      {phase === "ask" && run && (
        <section className="border-t border-rule px-6 py-6">
          <p className="text-[13px] text-steel">
            Última execução: {run.claims.length}{" "}
            {run.claims.length === 1 ? "afirmação" : "afirmações"} sobre{" "}
            <span className="text-ink">{run.question}</span>
          </p>
          <Button variant="solid" className="mt-3" onClick={() => setPhase("sentences")}>
            ver frase por frase
          </Button>
        </section>
      )}

      {phase === "sentences" && run && claims[index] && (
        <SentenceStep
          claim={claims[index]}
          index={index}
          claims={claims}
          citedEvidence={
            run.evidences.find((item) => item.unit_id === claims[index].cited_unit_id) ?? null
          }
        />
      )}

      {phase === "verdict" && run && <VerdictPanel run={run} />}

      {run && (
        <footer className="flex flex-wrap items-center gap-2 border-t border-rule px-6 py-4">
          <Button onClick={retreat} disabled={phase === "ask"}>
            voltar
          </Button>
          <Button
            variant="solid"
            onClick={advance}
            disabled={phase === "verdict" || (phase === "ask" && !run)}
          >
            {phase === "ask" ? "começar" : phase === "sentences" ? "próxima frase" : "fim"}
          </Button>
          <Button onClick={() => setInspecting(true)}>inspecionar (i)</Button>
          <span className="ml-auto flex gap-2">
            <Button onClick={() => onLoadRecorded("derivado")}>exemplo: soma</Button>
            <Button onClick={() => onLoadRecorded("bloqueio")}>exemplo: bloqueio</Button>
            <Button onClick={() => setPhase("ask")}>nova pergunta</Button>
          </span>
        </footer>
      )}

      {inspecting && run && <InspectPanel run={run} onClose={() => setInspecting(false)} />}
    </div>
  );
}
