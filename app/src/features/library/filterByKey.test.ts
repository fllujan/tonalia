import { makeKey } from "../../lib/keys";
import { compatibleWith, toggleKey } from "./filterByKey";

const am = makeKey(9, "minor");
const c = makeKey(0, "major");

describe("filterByKey", () => {
  it("filters on one key with its compatibles", () => {
    expect(compatibleWith(am)).toEqual({ keys: [{ root: 9, mode: "minor" }], compatible: true });
  });

  it("adds the first key with compatibles on and keeps the rest of the filter", () => {
    expect(toggleKey({ genres: ["Techno"] }, am)).toEqual({
      genres: ["Techno"],
      keys: [{ root: 9, mode: "minor" }],
      compatible: true,
    });
  });

  it("adds a second key without touching the compatible switch", () => {
    const next = toggleKey({ keys: [{ root: 9, mode: "minor" }], compatible: false }, c);
    expect(next.keys).toHaveLength(2);
    expect(next.compatible).toBe(false);
  });

  it("removes a key and switches compatibles off with the last one", () => {
    expect(toggleKey(compatibleWith(am), am)).toEqual({ keys: [], compatible: false });
  });
});
