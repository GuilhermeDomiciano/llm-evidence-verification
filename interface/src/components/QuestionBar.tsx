import { useState } from "react";
import { Button } from "@/components/ui/button";

const SUGERIDAS = [
  { label: "total de 2008", question: "Quantas internações no ano 2008?" },
  { label: "janeiro de 2008", question: "Quantas internações no ano 2008 e mes 1?" },
  {
    label: "faixa 10-14 em 2008",
    question: "Quantas internações na faixa 10-14 em 2008?",
  },
];

/** Uma pergunta que o corpus não pode responder, para você provocar o caso difícil. */
const FORA_DO_CORPUS = {
  label: "uma que ele deve recusar",
  question: "quem foi o campeão brasileiro de 2018?",
};

interface Props {
  onAsk: (question: string) => void;
  onLoadRecorded: (name: string) => void;
  busy: boolean;
}

export function QuestionBar({ onAsk, onLoadRecorded, busy }: Props) {
  const [text, setText] = useState("");

  return (
    <section className="px-6 py-10">
      <p className="text-[12px] tracking-[0.16em] text-steel uppercase">Demonstração ao vivo</p>
      <h1 className="mt-2 max-w-2xl font-display text-[28px] leading-tight sm:text-[34px]">
        Pergunte algo sobre internações obstétricas em Palmas, 2008 a 2025.
      </h1>

      <form
        className="mt-6 flex max-w-3xl flex-wrap gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (text.trim()) onAsk(text.trim());
        }}
      >
        <input
          value={text}
          onChange={(event) => setText(event.target.value)}
          aria-label="Pergunta"
          placeholder="quantas internações houve em janeiro de 2008?"
          className="min-w-0 flex-1 border-2 border-ink bg-white px-3 py-3 text-[16px] outline-none"
        />
        <Button variant="solid" className="px-6 py-3 text-[13px]" disabled={busy || !text.trim()}>
          {busy ? "executando…" : "perguntar"}
        </Button>
      </form>

      <p className="mt-5 text-[13px] text-steel">
        Ou use uma destas, que já sabemos o que o corpus responde:
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        {SUGERIDAS.map((item) => (
          <Button
            key={item.label}
            className="text-[13px] normal-case tracking-normal"
            disabled={busy}
            onClick={() => onAsk(item.question)}
          >
            {item.label}
          </Button>
        ))}
        <Button
          className="border-blocked text-[13px] normal-case tracking-normal text-blocked hover:bg-blocked-soft"
          disabled={busy}
          onClick={() => onAsk(FORA_DO_CORPUS.question)}
        >
          ↯ {FORA_DO_CORPUS.label}
        </Button>
      </div>

      <p className="mt-6 text-[13px] text-steel">
        Sem o servidor local no ar, use uma execução já gravada — ela mostra o mesmo fluxo, com
        dados reais de uma rodada anterior:
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button className="text-[13px] normal-case tracking-normal" onClick={() => onLoadRecorded("derivado")}>
          gravada: valor somado
        </Button>
        <Button className="text-[13px] normal-case tracking-normal" onClick={() => onLoadRecorded("bloqueio")}>
          gravada: frase bloqueada
        </Button>
      </div>
    </section>
  );
}
