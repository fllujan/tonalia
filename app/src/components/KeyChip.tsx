import { Pencil, TriangleAlert } from "lucide-react";
import type { CSSProperties } from "react";
import { useTranslation } from "react-i18next";
import { displayKey, type Key, type Notation } from "../lib/keys";
import { keyColor, LOW_CONFIDENCE, tagKeySuggestion } from "../lib/keyStyle";

interface KeyChipProps {
  musicalKey: Key;
  notation: Notation;
  confidence?: number | null;
  edited?: boolean;
  /** The key the file's tags carry, when they disagree with an unsure analysis. */
  tagKey?: Key | null;
}

/**
 * Key pill (DESIGN 2.3, 5.2): the key's wheel colour as a solid fill with dark `on-key`
 * text, the same in both themes, so a long list reads at a glance. The key is always
 * written out, so it never relies on colour alone; low confidence adds a dashed outline
 * around the pill and a warning icon.
 */
export function KeyChip({
  musicalKey,
  notation,
  confidence,
  edited = false,
  tagKey = null,
}: KeyChipProps) {
  const { t } = useTranslation();
  const color = keyColor(musicalKey);
  const label = displayKey(musicalKey, notation);
  const low = !edited && confidence != null && confidence < LOW_CONFIDENCE;
  const style = {
    "--chip": color,
    backgroundColor: "var(--chip)",
    color: "var(--color-on-key)",
  } as CSSProperties;
  const details = [
    edited ? t("key.edited") : null,
    low ? t("key.lowConfidence", { percent: Math.round((confidence ?? 0) * 100) }) : null,
    tagKey ? t("key.tagSays", { key: displayKey(tagKey, notation) }) : null,
  ].filter(Boolean);
  return (
    <span
      style={style}
      title={details.length ? `${label} · ${details.join(" · ")}` : label}
      className={`inline-flex h-6 min-w-11 items-center justify-center gap-1 rounded-pill px-2.5 font-mono text-data font-semibold ${low ? "outline-dashed outline-[1.5px] outline-offset-2 outline-text" : ""}`}
    >
      {label}
      {low && (
        <TriangleAlert aria-label={t("key.lowConfidenceShort")} size={12} strokeWidth={2.25} />
      )}
      {edited && <Pencil aria-label={t("key.edited")} size={11} strokeWidth={2.25} />}
    </span>
  );
}

/** A track's key doubts and edits, to spread on its chip wherever the track shows
 * (DESIGN 5.2: the warning and the pencil belong to the chip, not to one screen). */
export function keyStates(track: {
  keyRoot?: number | null;
  keyMode?: "major" | "minor" | null;
  keyConfidence?: number | null;
  tagKey?: { root: number; mode: "major" | "minor" } | null;
  editedFields?: readonly string[] | null;
}): { confidence: number | null; edited: boolean; tagKey: Key | null } {
  return {
    confidence: track.keyConfidence ?? null,
    edited: track.editedFields?.includes("key") ?? false,
    tagKey: tagKeySuggestion(track),
  };
}
