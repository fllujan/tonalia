// Browser preview (and tests) of the personal key methods: compares the sample tracks'
// keys with their tag keys and "calibrates" by trusting the tags on unsure tracks whose
// tag key is a near neighbour (fifth, relative or parallel), so the whole card can be tried without the engine.
import { type Key, keysEqual, makeKey, wheelLetter, wheelNumber } from "../lib/keys";
import type {
  KeyAgreement,
  KeyCalibrateResult,
  KeyComparison,
  KeyPersonalStatus,
  TrackSummary,
} from "../lib/rpc.types";

const NEEDED = 50;
type Confusion = "correct" | "fifth" | "relative" | "parallel" | "other";
const CREDIT: Record<Confusion, number> = {
  correct: 1,
  fifth: 0.5,
  relative: 0.3,
  parallel: 0.2,
  other: 0,
};

function category(estimate: Key, reference: Key): Confusion {
  if (keysEqual(estimate, reference)) return "correct";
  if (estimate.root === reference.root) return "parallel";
  const [a, b] = [wheelNumber(estimate), wheelNumber(reference)];
  if (a === b) return "relative";
  if (wheelLetter(estimate) === wheelLetter(reference) && [1, 11].includes((a - b + 12) % 12))
    return "fifth";
  return "other";
}

function agreement(pairs: [Key, Key][]): KeyAgreement {
  const confusions: Record<Confusion, number> = {
    correct: 0,
    fifth: 0,
    relative: 0,
    parallel: 0,
    other: 0,
  };
  let credit = 0;
  for (const [est, ref] of pairs) {
    const c = category(est, ref);
    confusions[c] += 1;
    credit += CREDIT[c];
  }
  const n = pairs.length;
  return {
    tracks: n,
    exact: n ? confusions.correct / n : 0,
    mirex: n ? credit / n : 0,
    confusions,
  };
}

export function createFakeKeyPersonal(
  getTracks: () => TrackSummary[],
  setTracks: (update: (tracks: TrackSummary[]) => TrackSummary[]) => void,
) {
  let model: "default" | "personal" = "default";
  let report: KeyPersonalStatus["calibration"] = null;
  const original = new Map<number, Pick<TrackSummary, "keyRoot" | "keyMode">>();

  const tagKey = (t: TrackSummary) => (t.tagKey ? makeKey(t.tagKey.root, t.tagKey.mode) : null);
  const analysed = (t: TrackSummary) =>
    t.keyRoot != null && t.keyMode ? makeKey(t.keyRoot, t.keyMode) : null;
  const references = () =>
    getTracks().filter((t) => tagKey(t) && analysed(t) && !(t.editedFields ?? []).includes("key"));
  const pairs = (tracks: TrackSummary[], pick: (t: TrackSummary) => Key) =>
    tracks.map((t) => [pick(t), tagKey(t) as Key] as [Key, Key]);
  /** The "calibrated" key: the tags' when the analysis is unsure and they are close. */
  const calibrated = (t: TrackSummary): Key => {
    const tag = tagKey(t) as Key;
    const own = analysed(t) as Key;
    const unsure = (t.keyConfidence ?? 1) < 0.5;
    return unsure && category(own, tag) !== "other" ? tag : own;
  };
  const before = (t: TrackSummary): Key => {
    const o = original.get(t.id);
    return o?.keyRoot != null && o.keyMode ? makeKey(o.keyRoot, o.keyMode) : (analysed(t) as Key);
  };
  const status = (): KeyPersonalStatus => ({
    references: references().length,
    needed: NEEDED,
    model,
    calibration: report,
  });

  return {
    call(method: string, params: unknown): unknown {
      switch (method) {
        case "keyPersonal.status":
          return status();
        case "keyPersonal.readTags": {
          const tracks = getTracks();
          return {
            scanned: tracks.length,
            found: tracks.filter((t) => t.tagKey).length,
            writtenByTonalia: 0,
            unreadable: 0,
          };
        }
        case "keyPersonal.compare": {
          const refs = references();
          const all = getTracks().filter((t) => t.tagKey);
          return {
            withTagKey: all.length,
            needsReanalysis: 0,
            protected: all.filter((t) => (t.editedFields ?? []).includes("key")).length,
            agreement: agreement(pairs(refs, (t) => analysed(t) as Key)),
            inCandidates: refs.filter((t) => keysEqual(calibrated(t), tagKey(t))).length,
            status: status(),
          } satisfies KeyComparison;
        }
        case "keyPersonal.calibrate": {
          const refs = references();
          if (refs.length < NEEDED)
            throw {
              code: -32602,
              message: "not enough references",
              data: {
                reason: "not_enough_references",
                params: { count: String(refs.length), needed: String(NEEDED) },
              },
            };
          const apply = Boolean((params as { apply?: boolean } | undefined)?.apply);
          const beforeAgreement = agreement(pairs(refs, before));
          const after = agreement(pairs(refs, calibrated));
          const improves = after.mirex > beforeAgreement.mirex;
          let updated = 0;
          if (apply && improves) {
            setTracks((tracks) =>
              tracks.map((t) => {
                if (!tagKey(t) || !analysed(t) || (t.editedFields ?? []).includes("key")) return t;
                const k = calibrated(t);
                if (keysEqual(k, analysed(t))) return t;
                updated += 1;
                if (!original.has(t.id))
                  original.set(t.id, { keyRoot: t.keyRoot, keyMode: t.keyMode });
                return { ...t, keyRoot: k.root, keyMode: k.mode };
              }),
            );
            model = "personal";
            report = {
              tracks: refs.length,
              before: beforeAgreement,
              after,
              calibratedAt: new Date().toISOString(),
            };
          }
          return {
            tracks: refs.length,
            before: beforeAgreement,
            after,
            improves,
            applied: apply && improves,
            updated,
            status: status(),
          } satisfies KeyCalibrateResult;
        }
        case "keyPersonal.revert": {
          const updated = original.size;
          setTracks((tracks) =>
            tracks.map((t) => (original.has(t.id) ? { ...t, ...original.get(t.id) } : t)),
          );
          original.clear();
          model = "default";
          return { updated, status: status() };
        }
        default:
          throw { code: -32601, message: `unknown method ${method}` };
      }
    },
  };
}
