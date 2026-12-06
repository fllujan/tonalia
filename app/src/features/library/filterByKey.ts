// Filtering the library by a key picked on a harmonic wheel (DESIGN 5.11: "click a key =
// filter compatibles"). Shared by the track detail and the sidebar wheel.
import type { Key } from "../../lib/keys";
import type { TrackFilter } from "../../lib/rpc.types";

const same = (a: { root: number; mode: string }, b: Key) => a.root === b.root && a.mode === b.mode;

/** Only tracks compatible with `key`. */
export function compatibleWith(key: Key): TrackFilter {
  return { keys: [{ root: key.root, mode: key.mode }], compatible: true };
}

/**
 * `filter` with `key` added or taken away. Adding the first key also turns on
 * "include compatibles", so one click shows what mixes with it.
 */
export function toggleKey(filter: TrackFilter, key: Key): TrackFilter {
  const keys = filter.keys ?? [];
  if (keys.some((k) => same(k, key))) {
    const rest = keys.filter((k) => !same(k, key));
    return {
      ...filter,
      keys: rest,
      compatible: rest.length ? (filter.compatible ?? false) : false,
    };
  }
  return {
    ...filter,
    keys: [...keys, { root: key.root, mode: key.mode }],
    compatible: keys.length ? (filter.compatible ?? false) : true,
  };
}
