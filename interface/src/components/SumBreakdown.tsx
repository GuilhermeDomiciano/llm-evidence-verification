import type { Derivation } from "@/types";

/** O último campo de uma linha de CSV é a quantidade que ela registra. */
function measured(spanText: string): string {
  const fields = spanText.split(";");
  return fields[fields.length - 1] ?? "";
}

function isSum(formula: string): boolean {
  return formula.startsWith("sum(");
}

/**
 * Mostra a conta, não só o resultado.
 *
 * O valor derivado não está escrito em nenhuma linha da fonte. Exibir a soma
 * parcela por parcela é o que transforma proveniência em algo que o leitor
 * confere na tela, em vez de aceitar.
 */
export function SumBreakdown({ derivation }: { derivation: Derivation }) {
  const parts = derivation.inputs.map((input) => measured(input.span_text));
  const shown = parts.slice(0, 8);
  const hidden = parts.length - shown.length;

  return (
    <div className="mt-3 border border-rule bg-panel p-3">
      <p className="text-[13px]">
        Este número <strong>não está escrito</strong> em nenhuma linha do arquivo. Ele foi{" "}
        {isSum(derivation.formula) ? "somado" : "calculado"} a partir de{" "}
        {derivation.inputs.length === 1 ? "1 linha" : `${derivation.inputs.length} linhas`}.
      </p>

      <p className="mt-2 font-mono text-[13px] break-words">
        {isSum(derivation.formula) ? (
          <>
            {shown.join(" + ")}
            {hidden > 0 && ` + … (${hidden} restantes)`} = <strong>{derivation.value}</strong>
          </>
        ) : (
          <>
            {parts.length === 2 ? `${parts[1]} − ${parts[0]}` : derivation.formula} ={" "}
            <strong>{derivation.value}</strong>
          </>
        )}
      </p>

      <details className="mt-2">
        <summary className="cursor-pointer text-[13px] text-steel underline">
          confira você mesmo: as linhas exatas, com posição no arquivo
        </summary>
        <ul className="mt-2 space-y-1">
          {derivation.inputs.map((input) => (
            <li key={`${input.context_id}-${input.span_start}`} className="font-mono text-[12px]">
              {input.span_text}{" "}
              <span className="text-steel">
                (posição {input.span_start}–{input.span_end})
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 font-mono text-[11px] break-all text-steel">
          regra aplicada: {derivation.formula}
          <br />
          impressão digital da fonte: {derivation.inputs[0]?.context_sha256}
        </p>
      </details>
    </div>
  );
}
