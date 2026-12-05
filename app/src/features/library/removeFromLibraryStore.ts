// The tracks "Quitar de la biblioteca" is about to remove: the dialog opens when set.
import { create } from "zustand";

export const useRemoveFromLibrary = create<{
  trackIds: number[] | null;
  open: (trackIds: number[]) => void;
  close: () => void;
}>((set) => ({
  trackIds: null,
  open: (trackIds) => set({ trackIds: trackIds.length ? trackIds : null }),
  close: () => set({ trackIds: null }),
}));
