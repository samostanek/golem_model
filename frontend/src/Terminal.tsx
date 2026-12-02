import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { complete, execute } from "./commands";
import { sessionTag, store, useStore } from "./store";

export function Terminal() {
  const lines = useStore((s) => s.lines);
  const busy = useStore((s) => s.busy);
  const session = useStore((s) => s.session);
  const reference = useStore((s) => s.sessions?.reference ?? null);
  const [input, setInput] = useState("");
  const [histPos, setHistPos] = useState<number | null>(null);
  const draft = useRef("");
  const scroller = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);

  useLayoutEffect(() => {
    const el = scroller.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [lines, busy]);

  useLayoutEffect(() => {
    const el = field.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [input]);

  useEffect(() => {
    if (!busy) field.current?.focus();
  }, [busy]);

  const submit = async () => {
    const text = input;
    if (!text.trim() || busy) return;
    setInput("");
    setHistPos(null);
    await execute(text);
  };

  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    const el = e.currentTarget;
    const history = store.get().history;
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submit();
    } else if (e.key === "l" && e.ctrlKey) {
      e.preventDefault();
      store.set({ lines: [] });
    } else if (e.key === "ArrowUp" && !el.value.slice(0, el.selectionStart).includes("\n")) {
      if (!history.length) return;
      e.preventDefault();
      const pos = histPos === null ? history.length - 1 : Math.max(0, histPos - 1);
      if (histPos === null) draft.current = input;
      setHistPos(pos);
      setInput(history[pos]);
    } else if (e.key === "ArrowDown" && !el.value.slice(el.selectionEnd).includes("\n") && histPos !== null) {
      e.preventDefault();
      const pos = histPos + 1;
      if (pos >= history.length) {
        setHistPos(null);
        setInput(draft.current);
      } else {
        setHistPos(pos);
        setInput(history[pos]);
      }
    } else if (e.key === "Tab") {
      e.preventDefault();
      const options = complete(input);
      if (options.length === 1) {
        const parts = input.split(/\s+/);
        parts[parts.length - 1] = options[0];
        setInput(parts.join(" ") + " ");
      } else if (options.length > 1) {
        store.print("muted", options.join("  "));
      }
    }
  };

  const tag = sessionTag(session, reference);
  return (
    <section className="terminal" onClick={() => window.getSelection()?.isCollapsed && field.current?.focus()}>
      <div className="term-scroll" ref={scroller} role="log" aria-live="polite">
        {lines.map((l) => (
          <div key={l.id} className={`tl tl-${l.kind}`}>
            {l.text || " "}
          </div>
        ))}
        {busy && (
          <div className="tl tl-muted">
            <span className="spinner" aria-hidden /> {busy}
          </div>
        )}
      </div>
      <div className="term-input">
        <span className={`prompt ${tag === "new" ? "prompt-new" : ""}`}>[{tag}]$</span>
        <textarea
          ref={field}
          value={input}
          rows={1}
          spellCheck={false}
          autoCapitalize="off"
          autoComplete="off"
          aria-label="console input"
          placeholder={busy ? "" : "./Dirigent.sh --discharge …   or   help"}
          onChange={(e) => {
            setInput(e.target.value);
            setHistPos(null);
          }}
          onKeyDown={onKey}
          disabled={!!busy}
        />
      </div>
    </section>
  );
}
