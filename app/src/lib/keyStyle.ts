import { type Key, keysEqual, makeKey, wheelLetter, wheelNumber } from "./keys";

/** The key of a track (summary or detail), or null before it is known. */
export function trackKey(track: {
  keyRoot?: number | null;
  keyMode?: "major" | "minor" | null;
}): Key | null {
  return track.keyRoot == null || track.keyMode == null
    ? null
    : makeKey(track.keyRoot, track.keyMode);
}

/** Below this confidence the key is flagged discreetly (SPEC 2.2). */
export const LOW_CONFIDENCE = 0.5;

/**
 * The key the file's own tags carry (another program's, never Tonalia's), offered when the
 * analysis is unsure and the tags disagree. Never for a key the user set by hand.
 */
export function tagKeySuggestion(track: {
  keyRoot?: number | null;
  keyMode?: "major" | "minor" | null;
  keyConfidence?: number | null;
  tagKey?: { root: number; mode: "major" | "minor" } | null;
  editedFields?: readonly string[] | null;
}): Key | null {
  const analysed = trackKey(track);
  if (!track.tagKey || !analysed || track.editedFields?.includes("key")) return null;
  if (track.keyConfidence == null || track.keyConfidence >= LOW_CONFIDENCE) return null;
  const tag = makeKey(track.tagKey.root, track.tagKey.mode);
  return keysEqual(tag, analysed) ? null : tag;
}

/** CSS colour of a key: its position on the harmonic wheel (DESIGN 2.3). */
export function keyColor(key: Key): string {
  return `var(--color-key-${wheelNumber(key)}${wheelLetter(key).toLowerCase()})`;
}

/**
 * A musical colour (key, deck, cue, section) used as small text on a surface: mixed with
 * white in the dark theme and with black in the light one, the same way the key chips
 * write their key, so it stays AA on both (the raw light tones sit at ~2:1 on white).
 */
export function inkOf(color: string): string {
  return `color-mix(in srgb, ${color} var(--key-text-mix), var(--key-text-base))`;
}
