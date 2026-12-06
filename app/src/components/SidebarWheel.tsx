// The harmonic wheel, always at hand at the top of the sidebar (DESIGN 5.7, 5.11). It
// mirrors the library's key filter: clicking a key adds it (with its compatibles) or
// takes it away. It folds to its title, and starts folded in a short window so the
// navigation keeps its room.
import { ChevronDown } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { makeKey } from "../lib/keys";
import { SHORT_WINDOW, useMediaQuery } from "../lib/useMediaQuery";
import { toggleKey } from "../features/library/filterByKey";
import { useLibraryStore } from "../features/library/store";
import { useViewStore } from "../features/navigation/viewStore";
import { useSettings } from "../features/settings/api";
import { HarmonicWheel } from "../features/wheel/HarmonicWheel";

const OPEN_KEY = "tonalia.sidebar.wheelOpen";
/** Views whose table follows the library filter; anywhere else, picking opens the library. */
const FILTERED_VIEWS = new Set(["library", "playlist"]);

function loadOpen(short: boolean): boolean {
  try {
    const saved = localStorage.getItem(OPEN_KEY);
    return saved == null ? !short : saved === "1";
  } catch {
    return !short;
  }
}

export function SidebarWheel() {
  const { t } = useTranslation();
  const short = useMediaQuery(SHORT_WINDOW);
  const [open, setOpen] = useState(() => loadOpen(short));
  const { notation } = useSettings();
  const filter = useLibraryStore((s) => s.filter);
  const selected = (filter.keys ?? []).map((k) => makeKey(k.root, k.mode));

  const toggle = () => {
    setOpen(!open);
    try {
      localStorage.setItem(OPEN_KEY, open ? "0" : "1");
    } catch {
      // Private mode: the wheel just forgets.
    }
  };

  return (
    <section
      aria-labelledby="sidebar-wheel"
      className="mx-3 mb-3 rounded-md border border-border bg-surface-2"
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls="sidebar-wheel-body"
        title={t(open ? "sidebar.wheel.collapse" : "sidebar.wheel.expand")}
        onClick={toggle}
        className="flex h-8 w-full items-center justify-between rounded-md px-3 text-text-2 transition-colors duration-hover hover:text-text"
      >
        <span id="sidebar-wheel" className="text-label uppercase">
          {t("wheel.title")}
        </span>
        <ChevronDown
          aria-hidden
          size={14}
          strokeWidth={1.5}
          className={`transition-transform duration-hover ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && (
        <div id="sidebar-wheel-body" className="grid place-items-center px-2 pb-3">
          <HarmonicWheel
            current={null}
            selected={selected}
            highlightCompatibles={filter.compatible ?? false}
            notation={notation}
            size={196}
            vivid
            label={t("sidebar.wheel.label")}
            onPick={(key) => {
              const library = useLibraryStore.getState();
              library.setFilter(toggleKey(library.filter, key));
              const views = useViewStore.getState();
              if (!FILTERED_VIEWS.has(views.view)) views.show("library");
            }}
          />
        </div>
      )}
    </section>
  );
}
