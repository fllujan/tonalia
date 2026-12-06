// Manual key / BPM edits from the library table (SPEC 2.14: they prevail over analysis).
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { KeyChip } from "../../components/KeyChip";
import { KeyGrid } from "../../components/KeyGrid";
import { Popover } from "../../components/Popover";
import type { Key, Notation } from "../../lib/keys";

interface KeyEditorProps {
  anchor: HTMLElement;
  current: Key | null;
  notation: Notation;
  onSave: (key: Key | null) => void;
  onClose: () => void;
  /** The key the file's tags carry, offered first when the analysis is unsure. */
  suggestion?: Key | null;
}

/** Key picker in a popover (table cells). */
export function KeyEditor({
  anchor,
  current,
  notation,
  onSave,
  onClose,
  suggestion = null,
}: KeyEditorProps) {
  const { t } = useTranslation();
  return (
    <Popover anchor={anchor} label={t("edit.keyTitle")} onClose={onClose}>
      <div className="mb-2 text-label uppercase text-text-3">{t("edit.keyTitle")}</div>
      {suggestion && (
        <TagKeySuggestion musicalKey={suggestion} notation={notation} onUse={onSave} />
      )}
      <KeyGrid current={current} notation={notation} onPick={onSave} />
      <div className="mt-3 flex justify-between gap-2">
        <button
          type="button"
          onClick={() => onSave(null)}
          className="h-7 rounded-sm px-2 text-control text-text-2 hover:bg-surface-3 hover:text-text"
        >
          {t("edit.noKey")}
        </button>
        <button
          type="button"
          onClick={onClose}
          className="h-7 rounded-sm border border-border bg-surface-3 px-3 text-control text-text"
        >
          {t("edit.cancel")}
        </button>
      </div>
    </Popover>
  );
}

/** "Según tus tags: 9A · Usar" (the key another program left in the file). */
export function TagKeySuggestion({
  musicalKey,
  notation,
  onUse,
}: {
  musicalKey: Key;
  notation: Notation;
  onUse: (key: Key) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="mb-3 flex items-center gap-2 rounded-sm border border-border bg-surface-2 py-1.5 pl-2.5 pr-1.5">
      <span className="text-control text-text-2">{t("key.fromTags")}</span>
      <KeyChip musicalKey={musicalKey} notation={notation} />
      <button
        type="button"
        onClick={() => onUse(musicalKey)}
        className="ml-auto h-7 rounded-sm px-2 text-control font-medium text-primary-ink transition-colors duration-hover hover:bg-surface-3"
      >
        {t("key.useTagKey")}
      </button>
    </div>
  );
}

interface BpmEditorProps {
  anchor: HTMLElement;
  current: number | null;
  onSave: (bpm: number | null) => void;
  onClose: () => void;
}

/** Numeric BPM input with ×2 / ÷2 (the usual octave fixes). */
export function BpmEditor({ anchor, current, onSave, onClose }: BpmEditorProps) {
  const { t } = useTranslation();
  const [text, setText] = useState(current == null ? "" : String(Number(current.toFixed(2))));
  const value = Number(text.replace(",", "."));
  const valid = text.trim() !== "" && Number.isFinite(value) && value > 0 && value <= 400;

  const scale = (factor: number) => {
    if (valid) setText(String(Number((value * factor).toFixed(2))));
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (valid) onSave(Number(value.toFixed(3)));
  };

  return (
    <Popover anchor={anchor} label={t("edit.bpmTitle")} onClose={onClose}>
      <form onSubmit={submit} className="flex w-[220px] flex-col gap-2.5">
        <label className="flex flex-col gap-1">
          <span className="text-label uppercase text-text-3">{t("edit.bpmTitle")}</span>
          <input
            data-autofocus
            inputMode="decimal"
            value={text}
            onChange={(e) => setText(e.target.value)}
            aria-invalid={!valid}
            className="h-8 rounded-sm border border-border bg-surface-3 px-2 font-mono text-data text-text outline-none focus:border-primary aria-[invalid=true]:border-danger"
          />
        </label>
        <div className="flex gap-1.5">
          {[
            { factor: 2, label: "×2", aria: t("edit.double") },
            { factor: 0.5, label: "÷2", aria: t("edit.half") },
          ].map(({ factor, label, aria }) => (
            <button
              key={label}
              type="button"
              aria-label={aria}
              disabled={!valid}
              onClick={() => scale(factor)}
              className="h-7 flex-1 rounded-sm border border-border bg-surface-3 font-mono text-control text-text disabled:opacity-40"
            >
              {label}
            </button>
          ))}
        </div>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="h-7 rounded-sm px-2 text-control text-text-2 hover:text-text"
          >
            {t("edit.cancel")}
          </button>
          <button
            type="submit"
            disabled={!valid}
            className="h-7 rounded-sm bg-primary px-3 text-control font-semibold text-white hover:bg-primary-hover disabled:opacity-40"
          >
            {t("edit.save")}
          </button>
        </div>
      </form>
    </Popover>
  );
}
