// "Tonalidad personal" card: comparison with the tags, calibrate → result → apply → revert.
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import i18n from "../../i18n";
import { calls, engine, invoke, renderWithQuery, resetEngine, track } from "../../test/fakeEngine";
import { KeyPersonalCard } from "./KeyPersonalCard";

vi.mock("@tauri-apps/api/core", () => ({
  invoke: (cmd: string, args: { method: string; params: unknown }) => invoke(cmd, args),
  convertFileSrc: (path: string) => `asset://localhost/${encodeURIComponent(path)}`,
}));

/** ``n`` analysed tracks whose tags carry a key; every 5th is unsure and its tags say
 * the next key round the wheel (a fifth). */
function library(n: number) {
  engine.tracks = Array.from({ length: n }, (_, i) => {
    const unsure = i % 5 === 0;
    return track(i + 1, {
      keyRoot: 9,
      keyMode: "minor",
      keyConfidence: unsure ? 0.4 : 0.9,
      tagKey: unsure ? { root: 4, mode: "minor" } : { root: 9, mode: "minor" },
    });
  });
}

beforeEach(async () => {
  resetEngine();
  await i18n.changeLanguage("es");
});

test("compares, calibrates, applies and reverts", async () => {
  library(60);
  renderWithQuery(<KeyPersonalCard />);
  expect(await screen.findByText("80 %")).toBeInTheDocument(); // 48 of 60 agree
  expect(screen.getByText(/60 temas comparados/)).toBeInTheDocument();
  expect(screen.getByText("Quinta").nextSibling).toHaveTextContent("12");

  await userEvent.click(screen.getByRole("button", { name: "Calibrar" }));
  expect(await screen.findByText("Resultado de la calibración")).toBeInTheDocument();
  expect(screen.getByText("100 %")).toBeInTheDocument();
  expect(calls).toContainEqual({ method: "keyPersonal.calibrate", params: { apply: false } });

  await userEvent.click(screen.getByRole("button", { name: "Aplicar a la biblioteca" }));
  expect(await screen.findByText(/Calibración aplicada · 12 temas/)).toBeInTheDocument();
  expect(engine.tracks[0]?.keyRoot).toBe(4);
  await waitFor(() => expect(screen.getByText(/Usas tu calibración/)).toBeInTheDocument());

  await userEvent.click(screen.getByRole("button", { name: "Volver al modelo por defecto" }));
  await waitFor(() => expect(screen.queryByText(/Usas tu calibración/)).toBeNull());
  expect(engine.tracks[0]?.keyRoot).toBe(9);
});

test("needs 50 compared tracks before calibrating", async () => {
  library(20);
  renderWithQuery(<KeyPersonalCard />);
  expect(await screen.findByText("Hacen falta 50 temas comparados (hay 20)")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Calibrar" })).toBeDisabled();
});

test("reads the key from the tags", async () => {
  engine.tracks = [track(1, { tagKey: null })];
  renderWithQuery(<KeyPersonalCard />);
  expect(await screen.findByText(/Ningún tema tiene todavía/)).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Leer tonalidad de los tags" }));
  expect(await screen.findByRole("status")).toHaveTextContent("0 de 1 tema tiene");
});
