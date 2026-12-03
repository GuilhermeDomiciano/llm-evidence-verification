import { Badge } from "@/components/ui/badge";

interface Recall {
  hits: number;
  total: number;
}

interface Metrics {
  retrieval: {
    top_k: number;
    quota: Record<string, number>;
    recall: Record<string, Recall>;
    total: Recall;
    questions_without_unit: string[];
    note: string;
  };
  selection: Record<
    string,
    {
      macro_f1: number;
      contradicted_recall: number;
      approved: boolean;
      pairs_sha256?: string;
      measured_against?: string;
    }
  >;
}

export function MetricsScreen({ metrics }: { metrics: Metrics }) {
  const stale = Object.values(metrics.selection).some(
    (row) => row.pairs_sha256 === "desconhecido",
  );

  return (
    <div className="mx-auto max-w-4xl p-6">
      <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-steel">
        Avaliação · 60 perguntas
      </p>
      <h2 className="font-display text-3xl">Números medidos</h2>
      <p className="mt-2 max-w-2xl text-steel">
        Estes números vêm do conjunto das 60 perguntas, não da execução exibida na outra tela.
        Uma execução é um evento; uma medição é um agregado.
      </p>

      <h3 className="mt-8 font-display text-xl">Recuperação</h3>
      <p className="font-mono text-[11px] text-steel">
        k = {metrics.retrieval.top_k} · cota{" "}
        {Object.entries(metrics.retrieval.quota)
          .map(([key, value]) => `${key} ${value}`)
          .join(" · ")}
      </p>
      <table className="mt-3 w-full border border-rule bg-white text-left">
        <thead className="bg-panel font-mono text-[11px] uppercase tracking-[0.08em] text-steel">
          <tr>
            <th className="p-2">tipo de pergunta</th>
            <th className="p-2">recall</th>
          </tr>
        </thead>
        <tbody className="font-mono text-[12px]">
          {Object.entries(metrics.retrieval.recall).map(([kind, recall]) => (
            <tr key={kind} className="border-t border-rule">
              <td className="p-2">{kind}</td>
              <td className="p-2">
                {recall.hits}/{recall.total}
              </td>
            </tr>
          ))}
          <tr className="border-t-2 border-ink font-semibold">
            <td className="p-2">total</td>
            <td className="p-2">
              {metrics.retrieval.total.hits}/{metrics.retrieval.total.total}
            </td>
          </tr>
        </tbody>
      </table>
      <p className="mt-2 font-mono text-[11px] text-steel">
        sem unidade a recuperar: {metrics.retrieval.questions_without_unit.join(", ")} — a
        combinação não existe no corpus, então nenhum recuperador a encontraria.
      </p>

      <h3 className="mt-8 font-display text-xl">Verificadores</h3>
      <table className="mt-3 w-full border border-rule bg-white text-left">
        <thead className="bg-panel font-mono text-[11px] uppercase tracking-[0.08em] text-steel">
          <tr>
            <th className="p-2">candidato</th>
            <th className="p-2">macro-F1</th>
            <th className="p-2">recall contrad.</th>
            <th className="p-2">situação</th>
          </tr>
        </thead>
        <tbody className="font-mono text-[12px]">
          {Object.entries(metrics.selection).map(([name, row]) => (
            <tr key={name} className="border-t border-rule">
              <td className="p-2">{name}</td>
              <td className="p-2">{row.macro_f1.toFixed(3)}</td>
              <td className="p-2">{row.contradicted_recall.toFixed(2)}</td>
              <td className="p-2">
                <Badge tone={row.approved ? "verified" : "blocked"}>
                  {row.approved ? "aprovado" : "reprovado"}
                </Badge>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {stale && (
        <p className="mt-2 border-l-2 border-unverified pl-2 font-mono text-[11px] text-unverified">
          As linhas sem digest de pares foram medidas contra o conjunto anterior à correção do
          gabarito e são <strong>não estritamente comparáveis</strong> às demais.
        </p>
      )}
    </div>
  );
}
