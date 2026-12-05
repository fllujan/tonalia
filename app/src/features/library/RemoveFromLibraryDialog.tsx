// "Quitar de la biblioteca" (DESIGN 6.2, 6.15): takes tracks out of Tonalia, never off the
// disk. What Tonalia knew about them goes with them (the engine deletes their analysis,
// cues, favourites, history and their place in playlists), so it always asks first.
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Modal } from "../../components/Modal";
import { errorMessage } from "../../lib/errors";
import { formatCount } from "../../lib/format";
import { invalidateHistory } from "../history/api";
import { closePlayer, usePlayerStore } from "../player/playerStore";
import { useToastStore } from "../toast/toastStore";
import { libraryKeys, removeFromLibrary } from "./api";
import { useRemoveFromLibrary } from "./removeFromLibraryStore";
import { useLibraryStore } from "./store";

export function RemoveFromLibraryDialog() {
  const trackIds = useRemoveFromLibrary((s) => s.trackIds);
  return trackIds ? <Dialog trackIds={trackIds} /> : null;
}

function Dialog({ trackIds }: { trackIds: number[] }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const count = trackIds.length;
  const n = formatCount(count, i18n.language);
  const close = () => useRemoveFromLibrary.getState().close();

  const remove = async () => {
    setBusy(true);
    try {
      const playing = usePlayerStore.getState().track;
      if (playing && trackIds.includes(playing.id)) closePlayer();
      const removed = await removeFromLibrary(trackIds);
      useLibraryStore.getState().setSelected([]);
      void qc.invalidateQueries({ queryKey: libraryKeys.all });
      invalidateHistory(qc);
      useToastStore.getState().push({
        title: t("library.remove.done", {
          count: removed,
          n: formatCount(removed, i18n.language),
        }),
        tone: "neutral",
      });
      close();
    } catch (err) {
      setBusy(false);
      useToastStore.getState().push({
        title: t("library.remove.failed", { error: errorMessage(err) }),
        tone: "danger",
      });
    }
  };

  return (
    <Modal label={t("library.remove.title", { count, n })} onClose={close} width={480}>
      <div className="flex flex-col gap-3 p-5">
        <h2 className="font-display text-title">{t("library.remove.title", { count, n })}</h2>
        <p className="text-text">{t("library.remove.filesStay", { count })}</p>
        <p className="text-text-2">{t("library.remove.loses", { count })}</p>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            data-autofocus
            onClick={close}
            className="h-8 rounded-sm border border-border bg-surface-3 px-3 text-text"
          >
            {t("edit.cancel")}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void remove()}
            className="h-8 rounded-sm bg-danger-fill px-3 font-semibold text-white disabled:opacity-50"
          >
            {t("library.remove.confirm", { count, n })}
          </button>
        </div>
      </div>
    </Modal>
  );
}
