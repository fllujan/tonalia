// "Quitar de la biblioteca" (DESIGN 6.2): from "More actions" or Delete, always confirmed;
// Cmd/Ctrl+A selects every track of the list.
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../../App";
import i18n from "../../i18n";
import {
  calls,
  engine,
  invoke,
  listeners,
  renderWithQuery,
  resetEngine,
  track,
} from "../../test/fakeEngine";
import { useViewStore } from "../navigation/viewStore";
import { useToastStore } from "../toast/toastStore";
import { useLibraryStore } from "./store";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: (cmd: string, args: { method: string; params: unknown }) => invoke(cmd, args),
  convertFileSrc: (path: string) => `asset://localhost/${encodeURIComponent(path)}`,
}));
vi.mock("@tauri-apps/api/event", () => ({
  listen: (name: string, cb: (ev: { payload: unknown }) => void) => {
    listeners.set(name, cb);
    return Promise.resolve(() => listeners.delete(name));
  },
}));
vi.mock("@tauri-apps/api/webview", () => ({
  getCurrentWebview: () => ({ onDragDropEvent: () => Promise.resolve(() => undefined) }),
}));

beforeEach(async () => {
  resetEngine();
  localStorage.clear();
  useLibraryStore.setState({ search: "", sort: "added_at", descending: true, selected: [] });
  useToastStore.setState({ toasts: [] });
  useViewStore.setState({ view: "library", playlistId: null });
  engine.tracks = [
    track(1, { title: "Midnight Bloom", addedAt: "2026-10-01T10:00:00Z" }),
    track(2, { title: "Golden Hour Tide", addedAt: "2026-10-02T10:00:00Z" }),
    track(3, { title: "Neon Cathedral", addedAt: "2026-10-03T10:00:00Z" }),
  ];
  await i18n.changeLanguage("es");
});

function rowWith(text: string): HTMLElement {
  const row = screen.getAllByRole("row").find((r) => r.textContent?.includes(text));
  if (!row) throw new Error(`no row ${text}`);
  return row;
}

const removeCalls = () => calls.filter((c) => c.method === "library.remove");

it("removes the selection from the library after confirming", async () => {
  renderWithQuery(<App />);
  await userEvent.click(await screen.findByText("Neon Cathedral"));
  await userEvent.click(screen.getByRole("button", { name: "Más acciones" }));
  await userEvent.click(screen.getByRole("menuitem", { name: "Quitar de la biblioteca…" }));

  const dialog = await screen.findByRole("dialog", { name: "¿Quitar este tema de la biblioteca?" });
  expect(dialog).toHaveTextContent("no se borra");
  expect(removeCalls()).toHaveLength(0); // nothing happens before confirming
  await userEvent.click(within(dialog).getByRole("button", { name: "Quitar el tema" }));

  await waitFor(() =>
    expect(calls).toContainEqual({ method: "library.remove", params: { trackIds: [3] } }),
  );
  await waitFor(() => expect(screen.queryByText("Neon Cathedral")).not.toBeInTheDocument());
  expect(useLibraryStore.getState().selected).toEqual([]);
});

it("cancelling keeps the tracks", async () => {
  renderWithQuery(<App />);
  await userEvent.click(await screen.findByText("Midnight Bloom"));
  await userEvent.keyboard("{Delete}");
  const dialog = await screen.findByRole("dialog");
  await userEvent.click(within(dialog).getByRole("button", { name: "Cancelar" }));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(removeCalls()).toHaveLength(0);
  expect(rowWith("Midnight Bloom")).toBeInTheDocument();
});

it("Cmd+A selects the whole list and Delete offers to remove it", async () => {
  renderWithQuery(<App />);
  await userEvent.click(await screen.findByText("Golden Hour Tide"));
  await userEvent.keyboard("{Meta>}a{/Meta}");
  await waitFor(() => expect(useLibraryStore.getState().selected).toHaveLength(3));
  expect(calls.some((c) => c.method === "library.ids")).toBe(true);

  await userEvent.keyboard("{Delete}");
  const dialog = await screen.findByRole("dialog", { name: "¿Quitar 3 temas de la biblioteca?" });
  await userEvent.click(within(dialog).getByRole("button", { name: "Quitar 3 temas" }));
  await waitFor(() =>
    expect(calls).toContainEqual({ method: "library.remove", params: { trackIds: [3, 2, 1] } }),
  );
});
