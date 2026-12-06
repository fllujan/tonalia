// In-memory stand-in for the engine used by component tests. It answers the JSON-RPC
// methods the UI calls through `invoke("engine_request")` and lets tests emit events.
import { useAnalysisStore } from "../features/library/analysisStore";
import { fakeLibraryStats, fakeSpectrogram } from "../dev/fakeStats";
import { DEFAULT_SETTINGS, DEFAULT_TAG_OPTIONS } from "../features/settings/api";
import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { createFakeBuilder } from "../dev/fakeBuilder";
import { fakeMixPoints } from "../dev/fakeMix";
import { createFakeEnergy } from "../dev/fakeEnergy";
import { createFakeKeyPersonal } from "../dev/fakeKeyPersonal";
import { createFakeGrid } from "../dev/fakeGrid";
import { createFakeCueReview } from "../dev/fakeCueReview";
import { createFakeDjImport } from "../dev/fakeDjImport";
import { createFakeDuplicates } from "../dev/fakeDuplicates";
import { createFakeHistory } from "../dev/fakeHistory";
import { createFakeFavorites } from "../dev/fakeFavorites";
import { createFakePlaylists } from "../dev/fakePlaylists";
import { fakeSuggest } from "../dev/fakeSuggest";
import { fileStem } from "../lib/format";
import type { ThirdPartyListing, ThirdPartyPackage } from "../lib/system";
import { createQueryClient } from "../lib/queryClient";
import { pendingQuality } from "../features/library/quality";
import type {
  MixPointsParams,
  Cue,
  CueSetParams,
  CueSlotParams,
  LibraryQuery,
  QualityReviewParams,
  TrackDetail,
  Settings,
  SettingsUpdate,
  RenderSpec,
  StemExportParams,
  SuggestParams,
  TrackSummary,
  TrackUpdateParams,
  StemModelStatus,
  StemSet,
  StemsCacheInfo,
  GpuRuntimeStatus,
  TagBatchInfo,
} from "../lib/rpc.types";

type Listener = (ev: { payload: unknown }) => void;

export const listeners = new Map<string, Listener>();
export const calls: { method: string; params: unknown }[] = [];
export const revealed: string[] = [];
/** Rust-core commands other than engine requests (e.g. "open_logs_folder"). */
export const commands: string[] = [];

export const engine = {
  connected: true,
  tracks: [] as TrackSummary[],
  nextJobId: 1,
  settings: {
    notation: "alphanumeric",
    bpmDecimals: 2,
    cueCount: 8,
    bpmRange: [70, 180],
    analysisWorkers: 0,
    cueColors: DEFAULT_SETTINGS.cueColors,
    tagOptions: DEFAULT_TAG_OPTIONS,
    watchedFolders: [],
    stemModel: "htdemucs",
    stemDevice: "auto",
    dawFolder: "",
    stemExportFormat: "wav",
    stemExportTemplate: "{artist} - {title} ({stem}) [{key} {bpm}]",
    checkUpdates: true,
    importPolicy: DEFAULT_SETTINGS.importPolicy,
    historyAvoidDays: 0,
    mixPointStyle: "intro_outro",
  } as Required<Settings>,
  /** What tags.history returns. */
  tagHistory: [] as TagBatchInfo[],
  /** Extra detail fields per track id (merged into library.get). */
  details: new Map<number, Partial<TrackDetail>>(),
  cues: new Map<number, Cue[]>(),
  traktorStatus: { collectionPath: null as string | null, running: false },
  engineDjStatus: { collectionPath: null as string | null, running: false },
  stems: freshStems(),
  /** When set, render.preview fails with this message. */
  renderError: null as string | null,
  /** The generated attributions (null: the list was never generated). */
  thirdParty: freshThirdParty() as ThirdPartyListing | null,
};

function freshThirdParty(): ThirdPartyListing {
  const pkg = (
    name: string,
    license: string,
    component: ThirdPartyPackage["component"],
    note = "",
  ): ThirdPartyPackage => ({ name, version: "1.0.0", license, component, url: "", note });
  return {
    version: 1,
    target: "aarch64-apple-darwin",
    packages: [
      pkg("FFmpeg", "GPL-3.0-or-later", "bundled", "ffmpeg"),
      pkg("numpy", "BSD-3-Clause", "engine"),
      pkg("react", "MIT", "app"),
      pkg("serde", "MIT OR Apache-2.0", "core"),
    ],
    acknowledgements: [{ key: "keyProfiles" }],
  };
}

function freshStems() {
  return {
    models: [
      { model: "htdemucs", installed: false, totalBytes: 84_141_911, missingBytes: 84_141_911 },
      {
        model: "htdemucs_ft",
        installed: false,
        totalBytes: 336_565_084,
        missingBytes: 336_565_084,
      },
    ] as StemModelStatus[],
    accelerator: "mps" as "mps" | "cuda" | null,
    cache: { bytes: 0, tracks: 0 } as StemsCacheInfo,
    sets: new Map<number, StemSet>(),
    /** Windows with an NVIDIA GPU (SPEC 11.2); null = not offered. */
    gpuRuntime: null as GpuRuntimeStatus | null,
  };
}

/** A complete stem set for a track (what stems.get returns after a separation). */
export function stemSet(trackId: number, model: StemSet["model"] = "htdemucs"): StemSet {
  const dir = `/cache/stems/${trackId}-${model}`;
  return {
    trackId,
    model,
    vocals: `${dir}/vocals.flac`,
    drums: `${dir}/drums.flac`,
    bass: `${dir}/bass.flac`,
    other: `${dir}/other.flac`,
    instrumental: `${dir}/instrumental.flac`,
    createdAt: "2026-10-12T10:00:00Z",
  };
}

function detail(trackId: number): TrackDetail {
  const t = engine.tracks.find((x) => x.id === trackId);
  if (!t) throw { code: -32602, message: `unknown track ${trackId}` };
  const cues = engine.cues.get(trackId) ?? [];
  return { ...t, cueCount: cues.length, cues, ...engine.details.get(trackId) } as TrackDetail;
}

function setCue(p: CueSetParams): Cue {
  const cue: Cue = {
    slot: p.slot,
    positionSec: p.positionSec,
    label: p.label ?? null,
    color: p.color ?? null,
    source: "user",
  };
  const list = (engine.cues.get(p.trackId) ?? []).filter((c) => c.slot !== p.slot);
  engine.cues.set(
    p.trackId,
    [...list, cue].sort((a, b) => a.slot - b.slot),
  );
  return cue;
}

function updateTrack(p: TrackUpdateParams) {
  const t = engine.tracks.find((x) => x.id === p.trackId);
  if (!t) throw { code: -32602, message: `unknown track ${p.trackId}` };
  const edited = new Set(t.editedFields ?? []);
  if ("key" in p) {
    t.keyRoot = p.key?.root ?? null;
    t.keyMode = p.key?.mode ?? null;
    t.keyConfidence = null;
    edited.add("key");
  }
  if ("bpm" in p) {
    t.bpm = p.bpm ?? null;
    edited.add("bpm");
  }
  t.editedFields = [...edited].sort();
  return t;
}

export const fakePlaylists = createFakePlaylists(() => engine.tracks);
export const addPlaylist = fakePlaylists.add;
export const fakeFavorites = createFakeFavorites(() => engine.tracks);
const newFakeEnergy = () =>
  createFakeEnergy(
    () => engine.tracks,
    (update) => (engine.tracks = update(engine.tracks)),
  );
let fakeEnergy = newFakeEnergy();
const newFakeKeyPersonal = () =>
  createFakeKeyPersonal(
    () => engine.tracks,
    (update) => (engine.tracks = update(engine.tracks)),
  );
let fakeKeyPersonal = newFakeKeyPersonal();
const newFakeGrid = () =>
  createFakeGrid({
    detail,
    patch: (id, fields, cues) => {
      engine.details.set(id, { ...engine.details.get(id), ...fields });
      if (cues) engine.cues.set(id, cues);
    },
  });
let fakeGrid = newFakeGrid();
const newFakeCueReview = () => createFakeCueReview({ tracks: () => engine.tracks, detail });
let fakeCueReview = newFakeCueReview();
const newFakeDjImport = () => createFakeDjImport({ tracks: () => engine.tracks });
/** The import methods; tests finish its jobs with ``djImport.report``/``apply``. */
export let djImport = newFakeDjImport();
/** The duplicates methods; tests finish its scan with ``duplicates.scan()``. */
export let duplicates = createFakeDuplicates();
const newFakeHistory = () =>
  createFakeHistory(
    () => engine.tracks,
    (playlistId) => ({
      name: "",
      trackIds:
        fakePlaylists
          .select({ playlistId } as LibraryQuery, engine.tracks)
          ?.rows.map((t) => t.id) ?? [],
    }),
  );
/** The history methods; tests finish ``history.import`` with ``history.importHistory``. */
export let history = newFakeHistory();
const fakeBuilder = createFakeBuilder(
  () => engine.tracks,
  (playlistId) =>
    fakePlaylists.select({ playlistId } as LibraryQuery, engine.tracks)?.rows.map((t) => t.id) ??
    [],
);

export function track(id: number, overrides: Partial<TrackSummary> = {}): TrackSummary {
  return {
    id,
    path: `/Users/dj/Música/Track ${id}.flac`,
    title: `Track ${id}`,
    artist: "Lumen Drift",
    album: null,
    genre: "Melodic House",
    year: 2024,
    duration: 372,
    format: "flac",
    bitrate: 900,
    status: "pending",
    error: null,
    addedAt: "2026-10-11T09:30:00.000Z",
    artworkPath: null,
    keyRoot: null,
    keyMode: null,
    keyConfidence: null,
    bpm: null,
    energy: null,
    cueCount: 0,
    editedFields: [],
    qualityFlags: [],
    ...overrides,
  };
}

function list(q: LibraryQuery) {
  let rows = engine.tracks;
  if (q.sessionId != null) {
    rows = history.sessionTracks(q.sessionId) ?? [];
    if (q.sort === "position") {
      const offset = q.offset ?? 0;
      return { total: rows.length, items: rows.slice(offset, offset + (q.limit ?? 200)) };
    }
  }
  const filter = q.filter;
  if (filter) rows = rows.filter((r) => fakePlaylists.matches(r, filter));
  const inPlaylist = fakePlaylists.select(q, rows);
  if (inPlaylist) {
    rows = inPlaylist.rows;
    if (inPlaylist.ordered && q.sort === "position") {
      if (q.descending) rows = [...rows].reverse();
      const offset = q.offset ?? 0;
      return { total: rows.length, items: rows.slice(offset, offset + (q.limit ?? 200)) };
    }
  }
  if (q.qualityIssues != null) {
    rows = rows.filter((r) => pendingQuality(r).length > 0 === q.qualityIssues);
  }
  if (q.search) {
    const s = q.search.toLowerCase();
    rows = rows.filter((r) => `${r.title} ${r.artist} ${r.path}`.toLowerCase().includes(s));
  }
  const key = q.sort ?? "added_at";
  const field =
    key === "added_at"
      ? "addedAt"
      : key === "times_played"
        ? "timesPlayed"
        : key === "last_played"
          ? "lastPlayed"
          : key;
  // Like the engine: titles sort by the tag, or by the file name when untagged.
  const value = (r: TrackSummary) =>
    field === "title"
      ? (r.title ?? fileStem(r.path))
      : String((r as unknown as Record<string, unknown>)[field] ?? "");
  rows = [...rows].sort((a, b) => {
    const av = value(a);
    const bv = value(b);
    return av.localeCompare(bv, undefined, { numeric: true }) * (q.descending === false ? 1 : -1);
  });
  const offset = q.offset ?? 0;
  return { total: rows.length, items: rows.slice(offset, offset + (q.limit ?? 200)) };
}

export async function invoke(cmd: string, args: { method: string; params: unknown }) {
  if (cmd === "allow_playback") return null;
  if (cmd === "third_party_licenses") {
    if (!engine.thirdParty) throw "third-party list not found (binaries/licenses/third-party.json)";
    return engine.thirdParty;
  }
  if (cmd === "open_logs_folder" || cmd === "open_third_party_notices") {
    commands.push(cmd);
    return null;
  }
  if (cmd === "reveal_file") {
    revealed.push((args as unknown as { path: string }).path);
    return null;
  }
  calls.push(args);
  if (!engine.connected) throw { code: -32000, message: "engine not running" };
  switch (args.method) {
    case "engine.ping":
      return { pong: true };
    case "engine.version":
      return { protocol: 1, python: "3.11.9", version: "0.1.0" };
    case "library.list":
      return list((args.params ?? {}) as LibraryQuery);
    case "library.ids":
      return {
        ids: list({ ...(args.params as LibraryQuery), offset: 0, limit: 1_000_000 }).items.map(
          (t) => t.id,
        ),
      };
    case "library.remove": {
      const gone = new Set((args.params as { trackIds: number[] }).trackIds);
      const before = engine.tracks.length;
      engine.tracks = engine.tracks.filter((t) => !gone.has(t.id));
      return { removed: before - engine.tracks.length };
    }
    case "library.addPaths":
      return { jobId: `job-${engine.nextJobId++}` };
    case "job.cancel":
      return { cancelled: true };
    case "analysis.start":
      return { jobId: null, queued: 0 };
    case "analysis.reanalyze":
      return { jobId: null, queued: 0 };
    case "settings.get":
      return engine.settings;
    case "settings.set": {
      const update = args.params as SettingsUpdate;
      engine.settings = {
        notation: update.notation ?? engine.settings.notation,
        bpmDecimals: update.bpmDecimals ?? engine.settings.bpmDecimals,
        cueCount: update.cueCount ?? engine.settings.cueCount,
        bpmRange: update.bpmRange ?? engine.settings.bpmRange,
        analysisWorkers: update.analysisWorkers ?? engine.settings.analysisWorkers,
        cueColors: update.cueColors ?? engine.settings.cueColors,
        checkUpdates: update.checkUpdates ?? engine.settings.checkUpdates,
        tagOptions: {
          ...DEFAULT_TAG_OPTIONS,
          ...(update.tagOptions ?? engine.settings.tagOptions),
        },
        watchedFolders: update.watchedFolders ?? engine.settings.watchedFolders,
        stemModel: update.stemModel ?? engine.settings.stemModel,
        stemDevice: update.stemDevice ?? engine.settings.stemDevice,
        dawFolder: update.dawFolder ?? engine.settings.dawFolder,
        stemExportFormat: update.stemExportFormat ?? engine.settings.stemExportFormat,
        stemExportTemplate: update.stemExportTemplate ?? engine.settings.stemExportTemplate,
        importPolicy: update.importPolicy ?? engine.settings.importPolicy,
        historyAvoidDays: update.historyAvoidDays ?? engine.settings.historyAvoidDays,
        mixPointStyle: update.mixPointStyle ?? engine.settings.mixPointStyle,
      };
      return engine.settings;
    }
    case "library.stats":
      return fakeLibraryStats(engine.tracks);
    case "library.genres":
      return {
        genres: [
          { name: "Melodic House", count: 3 },
          { name: "Techno", count: 1 },
        ],
      };
    case "library.get":
      return detail((args.params as { trackId: number }).trackId);
    case "mix.points": {
      const p = args.params as MixPointsParams;
      return fakeMixPoints(p, detail(p.trackA), detail(p.trackB));
    }
    case "cues.list":
      return { cues: engine.cues.get((args.params as { trackId: number }).trackId) ?? [] };
    case "cues.set":
      return setCue(args.params as CueSetParams);
    case "cues.delete": {
      const p = args.params as CueSlotParams;
      const list = engine.cues.get(p.trackId) ?? [];
      engine.cues.set(
        p.trackId,
        list.filter((c) => c.slot !== p.slot),
      );
      return { deleted: list.some((c) => c.slot === p.slot) };
    }
    case "cues.resetAuto": {
      const id = (args.params as { trackId: number }).trackId;
      const auto = (engine.cues.get(id) ?? []).filter((c) => c.source === "auto");
      engine.cues.set(id, auto);
      return { cues: auto };
    }
    case "tags.preview": {
      const p = args.params as {
        trackIds: number[];
        options?: { commentTemplate?: string; writeReplaygain?: boolean };
      };
      return {
        items: p.trackIds.map((trackId) => {
          const t = engine.tracks.find((x) => x.id === trackId);
          const gain =
            p.options?.writeReplaygain && t?.replaygainDb != null
              ? [
                  {
                    field: "replaygain_track_gain",
                    before: null,
                    after: `${t.replaygainDb > 0 ? "+" : ""}${t.replaygainDb.toFixed(2)} dB`,
                  },
                  { field: "replaygain_track_peak", before: null, after: "0.988553" },
                ]
              : [];
          return {
            trackId,
            path: t?.path ?? "",
            changes: [
              ...gain,
              { field: "key", before: null, after: "8A" },
              {
                field: "comment",
                before: "Free download",
                after: `${p.options?.commentTemplate ?? ""} | Free download`,
              },
            ],
            error: null,
          };
        }),
      };
    }
    case "tags.cleanPreview":
    case "tags.editPreview": {
      const p = args.params as { trackIds: number[]; values?: Record<string, string> };
      return {
        items: p.trackIds.map((trackId) => ({
          trackId,
          path: engine.tracks.find((x) => x.id === trackId)?.path ?? "",
          changes: p.values
            ? Object.entries(p.values).map(([field, after]) => ({ field, before: "old", after }))
            : [{ field: "title", before: "01 - MIDNIGHT BLOOM", after: "Midnight Bloom" }],
          error: null,
        })),
      };
    }
    case "export.traktorStatus":
      return engine.traktorStatus;
    case "export.virtualdjStatus":
      return { collectionPath: null, running: false };
    case "export.engineDjStatus":
      return engine.engineDjStatus;
    case "export.rekordbox":
    case "export.traktor":
    case "export.serato":
    case "export.virtualdj":
    case "export.engineDj":
    case "tags.clean":
    case "tags.edit":
    case "tags.write":
    case "tags.undo":
      return { jobId: `job-${engine.nextJobId++}` };
    case "tags.history":
      return { items: engine.tagHistory };
    case "stems.status":
      return {
        models: engine.stems.models,
        accelerator: engine.stems.accelerator,
        cache: engine.stems.cache,
        gpuRuntime: engine.stems.gpuRuntime,
      };
    case "stems.removeGpu": {
      const g = engine.stems.gpuRuntime;
      if (g) engine.stems.gpuRuntime = { ...g, state: "not_installed", installedBytes: 0 };
      return {
        models: engine.stems.models,
        accelerator: engine.stems.accelerator,
        cache: engine.stems.cache,
        gpuRuntime: engine.stems.gpuRuntime,
      };
    }
    case "stems.get": {
      const p = args.params as { trackId: number };
      return { stems: engine.stems.sets.get(p.trackId) ?? null };
    }
    case "stems.clearCache":
      engine.stems.sets.clear();
      engine.stems.cache = { bytes: 0, tracks: 0 };
      return engine.stems.cache;
    case "stems.exportPreview":
      return exportPreview(args.params as StemExportParams);
    case "stems.downloadModel":
    case "stems.downloadGpu":
    case "stems.separate":
    case "stems.export":
      return { jobId: `job-${engine.nextJobId++}` };
    case "render.preview": {
      if (engine.renderError) throw { code: -32602, message: engine.renderError };
      const spec = args.params as RenderSpec;
      const t = engine.tracks.find((x) => x.id === spec.trackId);
      const source = spec.source ?? "mix";
      if (source !== "mix" && !engine.stems.sets.has(spec.trackId))
        throw { code: -32602, message: "the stems of this track are not separated yet" };
      const ratio = spec.targetBpm && t?.bpm ? t.bpm / spec.targetBpm : 1;
      const duration = (spec.duration ?? 30) * ratio;
      return {
        result: {
          path: `/data/cache/render/${spec.trackId}-${source}-${spec.start ?? 0}-${spec.semitones ?? 0}-${spec.duration ?? 0}.wav`,
          sampleRate: 44100,
          frames: Math.round(duration * 44100),
          duration,
          bpm: spec.targetBpm ?? t?.bpm ?? null,
          timeRatio: ratio,
          // A different first downbeat per track, so the sync has something to do.
          firstDownbeat: Math.round(((spec.trackId * 0.173) % 1) * 44100),
          cached: true,
        },
      };
    }
    case "suggest.mashups":
    case "suggest.mixouts":
      return fakeSuggest(
        engine.tracks,
        args.params as SuggestParams,
        args.method === "suggest.mashups" ? "mashup" : "mix",
      );
    case "track.update":
      return updateTrack(args.params as TrackUpdateParams);
    case "quality.spectrogram": {
      const { trackId } = args.params as { trackId: number };
      const found = engine.tracks.find((x) => x.id === trackId);
      if (!found)
        throw { code: -32602, message: "unknown track", data: { reason: "track_not_found" } };
      return fakeSpectrogram(found);
    }
    case "quality.review": {
      const { trackIds, reviewed } = args.params as QualityReviewParams;
      let updated = 0;
      engine.tracks = engine.tracks.map((t) => {
        if (!trackIds.includes(t.id) || t.status !== "ready") return t;
        updated += 1;
        return { ...t, qualityReviewed: reviewed === false ? [] : [...(t.qualityFlags ?? [])] };
      });
      return { updated };
    }
    default:
      if (args.method.startsWith("playlists.")) return fakePlaylists.call(args.method, args.params);
      if (args.method.startsWith("favorites.")) return fakeFavorites.call(args.method, args.params);
      if (args.method.startsWith("builder.")) return fakeBuilder.call(args.method, args.params);
      if (args.method.startsWith("energy.")) return fakeEnergy.call(args.method, args.params);
      if (args.method.startsWith("keyPersonal."))
        return fakeKeyPersonal.call(args.method, args.params);
      if (args.method.startsWith("grid.")) return fakeGrid.call(args.method, args.params);
      if (args.method.startsWith("cueReview.")) return fakeCueReview.call(args.method, args.params);
      if (
        args.method === "import.preview" ||
        args.method === "import.apply" ||
        args.method === "convert.plan" ||
        args.method === "convert.apply" ||
        args.method === "duplicates.scan" ||
        args.method === "history.import" ||
        args.method === "render.set"
      )
        return { jobId: `job-${engine.nextJobId++}` };
      if (args.method === "render.setFormats") return { formats: ["wav", "flac", "mp3"] };
      if (args.method.startsWith("duplicates.")) return duplicates.call(args.method, args.params);
      if (args.method.startsWith("history.")) return history.call(args.method, args.params);
      if (args.method.startsWith("import.")) return djImport.call(args.method, args.params);
      throw { code: -32601, message: `method not found: ${args.method}` };
  }
}

const STEM_LABELS: Record<string, string> = {
  mix: "Track",
  vocals: "Vocals",
  drums: "Drums",
  bass: "Bass",
  other: "Other",
  instrumental: "Instrumental",
};

/** Simplified stems.exportPreview: "<title> (<stem>).<ext>" in the chosen folder. */
function exportPreview(p: StemExportParams) {
  const folder = p.destination ?? engine.settings.dawFolder;
  if (!folder) throw { code: -32602, message: "choose a destination folder" };
  const ext = p.format ?? engine.settings.stemExportFormat;
  const names = p.items.map((item) => {
    const t = engine.tracks.find((x) => x.id === item.trackId);
    const source = item.source ?? "mix";
    const label = p.stemLabels?.[source] ?? STEM_LABELS[source];
    return `${t?.title ?? "?"} (${label}).${ext}`;
  });
  return { folder, names };
}

export function emit(channel: string, payload: unknown) {
  listeners.get(channel)?.({ payload });
}

export function resetEngine() {
  listeners.clear();
  useAnalysisStore.setState({ jobId: null, stages: {}, recent: [] });
  calls.length = 0;
  revealed.length = 0;
  commands.length = 0;
  engine.connected = true;
  engine.tracks = [];
  engine.nextJobId = 1;
  engine.settings = { ...DEFAULT_SETTINGS };
  engine.stems = freshStems();
  engine.details.clear();
  engine.tagHistory = [];
  engine.renderError = null;
  engine.thirdParty = freshThirdParty();
  engine.cues.clear();
  fakePlaylists.reset();
  fakeFavorites.reset();
  fakeEnergy = newFakeEnergy();
  fakeKeyPersonal = newFakeKeyPersonal();
  fakeGrid = newFakeGrid();
  fakeCueReview = newFakeCueReview();
  djImport = newFakeDjImport();
  duplicates = createFakeDuplicates();
  history = newFakeHistory();
  engine.traktorStatus = { collectionPath: null, running: false };
  engine.engineDjStatus = { collectionPath: null, running: false };
}

export function renderWithQuery(ui: ReactElement) {
  return render(<QueryClientProvider client={createQueryClient()}>{ui}</QueryClientProvider>);
}
