// The key the file's tags carry, suggested when the analysis is unsure (personal key
// calibration plan, step 2): on the chip, in the key editor and in the track detail.
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../../App";
import i18n from "../../i18n";
import { makeKey } from "../../lib/keys";
import { tagKeySuggestion } from "../../lib/keyStyle";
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
vi.mock("@tauri-apps/plugin-dialog", () => ({ open: vi.fn(), save: vi.fn() }));

const em = { root: 4, mode: "minor" } as const; // 9A

describe("tagKeySuggestion", () => {
  const unsure = { keyRoot: 9, keyMode: "minor", keyConfidence: 0.39, tagKey: em } as const;

  it("offers the tag key when the analysis is unsure and they disagree", () => {
    expect(tagKeySuggestion(unsure)).toEqual(makeKey(4, "minor"));
  });

  it("stays quiet when confident, when they agree or when the key was set by hand", () => {
    expect(tagKeySuggestion({ ...unsure, keyConfidence: 0.8 })).toBeNull();
    expect(tagKeySuggestion({ ...unsure, keyRoot: 4 })).toBeNull();
    expect(tagKeySuggestion({ ...unsure, editedFields: ["key"] })).toBeNull();
    expect(tagKeySuggestion({ ...unsure, tagKey: null })).toBeNull();
    expect(tagKeySuggestion({ ...unsure, keyRoot: null })).toBeNull();
  });
});

beforeEach(async () => {
  resetEngine();
  useLibraryStore.setState({
    search: "",
    sort: "title",
    descending: false,
    filter: {},
    selected: [],
  });
  useViewStore.setState({ view: "library", playlistId: null });
  engine.tracks = [
    track(1, { title: "Jamaican", keyRoot: 9, keyMode: "minor", keyConfidence: 0.39, tagKey: em }),
    track(2, { title: "Zoolander", keyRoot: 4, keyMode: "minor", keyConfidence: 0.79, tagKey: em }),
  ];
  await i18n.changeLanguage("es");
});

test("the key editor offers the tags' key and uses it", async () => {
  renderWithQuery(<App />);
  await screen.findByText("Jamaican");
  const unsure = screen.getByRole("button", { name: /^Tonalidad: 8A/ });
  expect(within(unsure).getByTitle(/Tus tags dicen 9A/)).toBeInTheDocument();
  await userEvent.click(unsure);
  const editor = await screen.findByRole("dialog");
  expect(within(editor).getByText("Según tus tags:")).toBeInTheDocument();
  await userEvent.click(within(editor).getByRole("button", { name: "Usar" }));
  await waitFor(() =>
    expect(calls).toContainEqual({
      method: "track.update",
      params: { trackId: 1, key: expect.objectContaining({ root: 4, mode: "minor" }) },
    }),
  );

  // A confident analysis that agrees with the tags offers nothing.
  const confident = screen.getByText("Zoolander").closest<HTMLElement>("[role=row]");
  if (!confident) throw new Error("no row");
  await userEvent.click(within(confident).getByRole("button", { name: /^Tonalidad: 9A/ }));
  expect(within(await screen.findByRole("dialog")).queryByText("Según tus tags:")).toBeNull();
});
