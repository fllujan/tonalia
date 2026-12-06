// Advanced filters (SPEC 2.14, DESIGN 6.2–6.3): a bar of dropdowns under the library
// header, one per everyday filter, each with its value and a button to take it off.
import {
  Activity,
  ChevronDown,
  CircleDot,
  Layers,
  type LucideIcon,
  SignalHigh,
  SlidersHorizontal,
  WandSparkles,
  X,
} from "lucide-react";
import { type ReactNode, useState } from "react";
import type { TFunction } from "i18next";
import { useTranslation } from "react-i18next";
import { Popover } from "../../components/Popover";
import { ScrollArea } from "../../components/ScrollArea";
import { displayKey, makeKey, type Notation } from "../../lib/keys";
import type { TrackFilter } from "../../lib/rpc.types";
import { usePlaylistTree } from "../playlists/api";
import { activeConditions, type FilterCondition, withoutCondition } from "../playlists/filter";
import { type FilterSection, FilterFields } from "../playlists/FilterFields";
import { SmartPlaylistDialog } from "../playlists/SmartPlaylistDialog";
import { useSettings } from "../settings/api";
import { useGenres } from "./api";
import { useLibraryStore } from "./store";

type BarSection = Exclude<FilterSection, "more"> | "more";

/** The conditions each button of the bar owns ("more" takes everything else). */
const OWNED: Record<BarSection, readonly FilterCondition[]> = {
  key: ["keys"],
  bpm: ["bpm"],
  energy: ["energy"],
  genres: ["genres"],
  more: ["statuses", "qualityIssues", "favorites", "playlistId", "played", "minPlays"],
};

const ICONS: Record<BarSection, LucideIcon> = {
  key: CircleDot,
  bpm: Activity,
  energy: SignalHigh,
  genres: Layers,
  more: SlidersHorizontal,
};

const LABELS: Record<BarSection, string> = {
  key: "filters.key",
  bpm: "filters.bpm",
  energy: "filters.energy",
  genres: "filters.genre",
  more: "filters.more",
};

/** The short value a button shows once its filter is on ("8A · compatibles", "122–128"). */
function shortValue(
  section: BarSection,
  f: TrackFilter,
  notation: Notation,
  t: TFunction,
  conditions: readonly FilterCondition[],
): string {
  switch (section) {
    case "key": {
      const keys = (f.keys ?? []).map((k) => displayKey(makeKey(k.root, k.mode), notation));
      const shown =
        keys.length > 2 ? `${keys.slice(0, 2).join(", ")} +${keys.length - 2}` : keys.join(", ");
      return f.compatible ? t("filters.short.compatible", { keys: shown }) : shown;
    }
    case "bpm":
      return bpmRange(f) + (f.bpmHalfDouble ? " · ×2" : "");
    case "energy":
      return energyRange(f);
    case "genres": {
      const genres = f.genres ?? [];
      return genres.length === 1
        ? (genres[0] ?? "")
        : t("filters.short.genres", { count: genres.length });
    }
    case "more":
      return String(conditions.length);
  }
}

/**
 * The filter bar (DESIGN 6.2–6.3, visual refresh 2026-12): one dropdown per everyday
 * filter, always in view under the header, each showing its value once it is on, plus
 * "More filters" for the rest. Changes apply as they are made.
 */
export function FilterBar({ children }: { children?: ReactNode }) {
  const { t } = useTranslation();
  const { notation } = useSettings();
  const filter = useLibraryStore((s) => s.filter);
  const setFilter = useLibraryStore((s) => s.setFilter);
  const genres = useGenres();
  const playlists = usePlaylistTree();
  const [open, setOpen] = useState<{ section: BarSection; anchor: HTMLElement } | null>(null);
  const [saving, setSaving] = useState(false);
  const active = activeConditions(filter);
  const playlistName = (id: number) => playlists.find((p) => p.id === id)?.name ?? "—";

  return (
    <div
      role="group"
      aria-label={t("filters.bar")}
      className="flex shrink-0 items-center gap-2 border-b border-border px-5 py-2.5"
    >
      {(Object.keys(OWNED) as BarSection[]).map((section) => {
        const Icon = ICONS[section];
        const owned = active.filter((c) => OWNED[section].includes(c));
        const on = owned.length > 0;
        const label = t(LABELS[section]);
        const value = on ? shortValue(section, filter, notation, t, owned) : null;
        const described = owned.map((c) => chipLabel(c, filter, notation, t, playlistName));
        const disabled = section === "genres" && genres.length === 0 && !on;
        return (
          <div key={section} className="flex shrink-0 items-center">
            <button
              type="button"
              aria-haspopup="dialog"
              aria-expanded={open?.section === section}
              aria-label={
                value
                  ? section === "more"
                    ? `${label}: ${described.join(" · ")}`
                    : described.join(" · ")
                  : label
              }
              title={described.length ? described.join(" · ") : undefined}
              disabled={disabled}
              onClick={(e) => setOpen({ section, anchor: e.currentTarget })}
              className={`flex h-[30px] items-center gap-1.5 whitespace-nowrap border px-2.5 transition-colors duration-hover disabled:opacity-40 ${on ? "rounded-l-sm border-primary bg-primary-soft text-text" : "rounded-sm border-border bg-surface-3 text-text-2 hover:border-border-strong hover:text-text"}`}
            >
              <Icon
                aria-hidden
                size={15}
                strokeWidth={1.5}
                className={on ? "text-primary-ink" : undefined}
              />
              {/* With a value on, narrow windows keep the icon and the value. */}
              <span className={value ? "hidden xl:inline" : undefined}>{label}</span>
              {value &&
                (section === "more" ? (
                  <span className="grid h-[18px] min-w-[18px] place-items-center rounded-pill bg-primary px-1 font-mono text-[11px] text-white">
                    {value}
                  </span>
                ) : (
                  <span
                    className={
                      section === "genres" ? "max-w-[140px] truncate" : "font-mono text-[13px]"
                    }
                  >
                    {value}
                  </span>
                ))}
              <ChevronDown aria-hidden size={14} strokeWidth={1.5} className="text-text-3" />
            </button>
            {on && (
              <button
                type="button"
                aria-label={t("filters.remove", { label: described.join(" · ") })}
                title={t("filters.remove", { label: described.join(" · ") })}
                onClick={() => setFilter(owned.reduce((f, c) => withoutCondition(f, c), filter))}
                className="grid h-[30px] w-7 place-items-center rounded-r-sm border border-l-0 border-primary bg-primary-soft text-text-2 transition-colors duration-hover hover:text-text"
              >
                <X size={13} strokeWidth={1.5} />
              </button>
            )}
          </div>
        );
      })}
      {active.length > 0 && (
        <>
          <button
            type="button"
            onClick={() => setFilter({})}
            className="h-[30px] shrink-0 whitespace-nowrap rounded-sm px-2 text-text-2 underline-offset-4 transition-colors duration-hover hover:bg-surface-2 hover:text-text hover:underline"
          >
            {t("filters.reset")}
          </button>
          <button
            type="button"
            onClick={() => setSaving(true)}
            aria-label={t("filters.saveSmart")}
            title={t("filters.saveSmart")}
            className="grid size-[30px] shrink-0 place-items-center rounded-sm text-text-2 transition-colors duration-hover hover:bg-surface-2 hover:text-text"
          >
            <WandSparkles size={15} strokeWidth={1.5} />
          </button>
        </>
      )}
      <div className="ml-auto flex shrink-0 items-center gap-2">{children}</div>
      {open && (
        <Popover anchor={open.anchor} label={t(LABELS[open.section])} onClose={() => setOpen(null)}>
          <ScrollArea
            frameClassName="-m-3"
            className={`max-h-[calc(100vh-140px)] overflow-auto p-4 ${open.section === "key" ? "w-[300px]" : open.section === "more" ? "w-[420px]" : "w-[340px]"}`}
          >
            <FilterFields
              value={filter}
              onChange={setFilter}
              notation={notation}
              showPlaylist
              sections={[open.section]}
            />
          </ScrollArea>
        </Popover>
      )}
      {saving && <SmartPlaylistDialog initialFilter={filter} onClose={() => setSaving(false)} />}
    </div>
  );
}

const decimal = (n: number) => String(Number(n.toFixed(2)));

/** "122–128", "≥ 120" or "≤ 128". */
function bpmRange(f: TrackFilter): string {
  return f.bpmMin != null && f.bpmMax != null
    ? `${decimal(f.bpmMin)}–${decimal(f.bpmMax)}`
    : f.bpmMin != null
      ? `≥ ${decimal(f.bpmMin)}`
      : `≤ ${decimal(f.bpmMax ?? 0)}`;
}

/** "6", "4–7", "≥ 6" or "≤ 4". */
function energyRange(f: TrackFilter): string {
  return f.energyMin != null && f.energyMax != null
    ? f.energyMin === f.energyMax
      ? `${f.energyMin}`
      : `${f.energyMin}–${f.energyMax}`
    : f.energyMin != null
      ? `≥ ${f.energyMin}`
      : `≤ ${f.energyMax ?? 10}`;
}

function chipLabel(
  condition: FilterCondition,
  f: TrackFilter,
  notation: Notation,
  t: TFunction,
  playlistName: (id: number) => string,
): string {
  switch (condition) {
    case "keys": {
      const keys = (f.keys ?? []).map((k) => displayKey(makeKey(k.root, k.mode), notation));
      return t(f.compatible ? "filters.chips.compatible" : "filters.chips.keys", {
        keys: keys.join(", "),
      });
    }
    case "bpm":
      return `BPM ${bpmRange(f)}${f.bpmHalfDouble ? " · ×2 / ÷2" : ""}`;
    case "energy":
      return t("filters.chips.energy", { range: energyRange(f) });
    case "genres":
      return t("filters.chips.genres", { genres: (f.genres ?? []).join(", ") });
    case "statuses":
      return t("filters.chips.status", {
        status: (f.statuses ?? []).map((s) => t(`filters.statuses.${s}`)).join(", "),
      });
    case "qualityIssues":
      return t(f.qualityIssues ? "filters.withIssues" : "filters.withoutIssues");
    case "favorites":
      return t("filters.chips.favorites");
    case "playlistId":
      return t("filters.chips.playlist", { name: playlistName(f.playlistId ?? -1) });
    case "played":
      return f.notPlayedDays != null
        ? t("filters.chips.notPlayed", { count: f.notPlayedDays })
        : t("filters.chips.playedRecently", { count: f.playedDays ?? 0 });
    case "minPlays":
      return t("filters.chips.minPlays", { count: f.minPlays ?? 0 });
  }
}
