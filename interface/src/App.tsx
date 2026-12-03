import { useEffect, useState } from "react";
import { DemoScreen } from "@/screens/DemoScreen";
import { MetricsScreen } from "@/screens/MetricsScreen";
import { Button } from "@/components/ui/button";
import { loadRecordedRun, requestLiveRun } from "@/data/runSource";
import type { Run } from "@/types";

const LIVE_ENDPOINT = "http://127.0.0.1:8000/ask";

export default function App() {
  const [screen, setScreen] = useState<"demo" | "metrics">("demo");
  const [run, setRun] = useState<Run | null>(null);
  const [metrics, setMetrics] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}metrics/metrics.json`)
      .then((response) => response.json())
      .then(setMetrics)
      .catch(() => setMetrics(null));
  }, []);

  function loadRecorded(name: string) {
    setError(null);
    loadRecordedRun(name)
      .then(setRun)
      .catch((cause) => setError(`Não foi possível abrir a execução gravada: ${cause}`));
  }

  async function ask(question: string) {
    setBusy(true);
    setError(null);
    try {
      setRun(await requestLiveRun(question, LIVE_ENDPOINT));
    } catch (cause) {
      setError(
        `${cause}. O modo ao vivo precisa do servidor local: rode "uv run evidence-governance serve" na pasta artefato.`,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen">
      <header className="flex flex-wrap items-center gap-3 border-b border-rule bg-panel px-6 py-3">
        <div className="mr-auto">
          <p className="text-[11px] tracking-[0.16em] text-steel uppercase">
            Arquitetura de IA governada por evidência
          </p>
          <p className="font-display text-lg leading-tight">
            {screen === "demo" ? "Demonstração" : "Avaliação"}
          </p>
        </div>
        <Button onClick={() => setScreen(screen === "demo" ? "metrics" : "demo")}>
          {screen === "demo" ? "números medidos" : "voltar à demonstração"}
        </Button>
      </header>

      {screen === "metrics" ? (
        metrics ? (
          <MetricsScreen metrics={metrics as never} />
        ) : (
          <p className="px-6 py-8 text-[14px] text-steel">
            Exporte as métricas primeiro: uv run evidence-governance export-metrics
          </p>
        )
      ) : (
        <DemoScreen
          run={run}
          busy={busy}
          error={error}
          onAsk={ask}
          onLoadRecorded={loadRecorded}
        />
      )}
    </div>
  );
}
