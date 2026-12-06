"""Shared JSON-RPC types.

This module is the single source of truth for the engine <-> app contract.
After changing it, regenerate ``app/src/lib/rpc.types.ts`` with ``scripts/gen-types``.

Fields are snake_case in Python and camelCase on the wire (alias generator).
"""

from pathlib import PurePath, PureWindowsPath
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel


class RpcModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, alias_generator=to_camel)


# ---- errors (SPEC 11.4) ----

# Stable codes of every engine error. The app translates by code (``lib/errors.ts``, with a
# test that each one has its es/en text); the English message is only the technical detail.
ErrorReason = Literal[
    "internal",
    "invalid_params",
    "method_not_found",
    "track_not_found",
    "playlist_not_found",
    "favorite_not_found",
    "batch_not_found",
    "file_not_found",
    "folder_not_found",
    "file_exists",
    "decode_failed",
    "no_audio",
    "unsupported_format",
    "read_failed",
    "write_failed",
    "verify_failed",
    "ffmpeg_missing",
    "rubberband_failed",
    "process_crashed",
    "program_running",
    "collection_not_found",
    "unsupported_version",
    "database_busy",
    "schema_too_new",
    "model_missing",
    "stems_missing",
    "download_failed",
    "network",
    "gpu_unavailable",
    "driver_too_old",
    "disk_full",
    "permission_denied",
    "not_analysed",
    "bpm_out_of_range",
    "out_of_track",
    "pool_empty",
    "invalid_set",
    "choose_folder",
    "name_empty",
    "undo_changed",
    "undo_mismatch",
    "m3u_only",
    "folder_no_tracks",
    "folder_inside",
    "playlist_kind",
    "favorite_same",
    "not_enough_ratings",
    "not_enough_references",
    "group_not_found",
    "session_not_found",
]


class ErrorInfo(RpcModel):
    """What went wrong, as a stable code plus the values its sentence needs (a file name,
    a program), next to the technical message it accompanies."""

    reason: ErrorReason
    params: dict[str, str] = Field(default_factory=dict)


class RpcErrorData(ErrorInfo):
    """``error.data`` of every JSON-RPC error the engine returns."""

    detail: str
    # The invalid fields, for ``invalid_params``.
    fields: list[dict[str, str]] | None = None


# ---- engine ----


class PingResult(RpcModel):
    pong: bool


class VersionResult(RpcModel):
    version: str
    protocol: int
    python: str


# ---- jobs ----


class JobStarted(RpcModel):
    job_id: str


class JobCancelParams(RpcModel):
    job_id: str


class JobCancelResult(RpcModel):
    cancelled: bool


JobStatus = Literal["done", "cancelled", "failed"]


class JobFinished(RpcModel):
    """Payload of the ``job.finished`` event."""

    job_id: str
    kind: str
    status: JobStatus
    result: dict[str, Any] | None = None
    error: str | None = None
    error_info: ErrorInfo | None = None


# ---- notifications ----


class ProgressParams(RpcModel):
    job_id: str
    track_id: int | None = None
    stage: str
    percent: float
    done: int | None = None
    total: int | None = None


class EventParams(RpcModel):
    type: str
    payload: dict[str, Any]


# ---- library ----

TrackStatus = Literal["pending", "analyzing", "ready", "error"]
KeyMode = Literal["major", "minor"]
# Same values as ``keys.Notation`` (kept here so the schema has no engine imports).
Notation = Literal["alphanumeric", "open_key", "classical", "classical_flat"]
# Demucs models (SPEC 2.16): fine-tuned bag (best quality) or the single fast model.
StemModel = Literal["htdemucs_ft", "htdemucs"]
# "auto" uses MPS (Apple Silicon) or CUDA when available, else the CPU.
StemDevice = Literal["auto", "cpu"]
StemName = Literal["vocals", "drums", "bass", "other", "instrumental"]
StemExportFormat = Literal["wav", "aiff", "flac"]
DEFAULT_STEM_TEMPLATE = "{artist} - {title} ({stem}) [{key} {bpm}]"
# Analysis fields the user can edit by hand; they prevail over (re)analysis.
EditableField = Literal["key", "bpm", "energy"]
# SPEC 2.7 quality checks; any of them puts the track in "Review quality".
QualityFlag = Literal["clipping", "low_bitrate", "fake_hq", "quiet", "silence_start", "silence_end"]
# How a DJ Mix transition is laid on the phrases (SPEC 14.1): B's intro over A's outro, B's
# drop landing as A's phrase ends, or a cut at the end of a phrase.
MixPointStyle = Literal["intro_outro", "drop_swap", "cut"]
SortColumn = Literal[
    "title", "artist", "album", "genre", "year", "duration", "bpm", "key", "energy",
    "added_at", "status", "format", "bitrate", "position", "times_played", "last_played",
    "replaygain",
]  # fmt: skip


class AddPathsParams(RpcModel):
    paths: list[str] = Field(min_length=1)
    analyze: bool = True  # queue new/changed tracks for analysis when the import ends


class FailedPath(RpcModel):
    path: str
    reason: str
    info: ErrorInfo | None = None


class AddPathsResult(RpcModel):
    added: int = 0
    updated: int = 0
    moved: int = 0
    unchanged: int = 0
    duplicates: int = 0
    failed: list[FailedPath] = Field(default_factory=list)


class KeyRef(RpcModel):
    root: int = Field(ge=0, le=11)
    mode: KeyMode


class TrackFilter(RpcModel):
    """Track conditions shared by smart playlists and the library filters (SPEC 2.11, 2.14).

    Every set condition must hold (AND); list conditions match any of their values (OR).
    """

    keys: list[KeyRef] = Field(default_factory=list)
    # Also match every key compatible with ``keys`` (SPEC 2.3 table, score > 0).
    compatible: bool = False
    bpm_min: float | None = Field(default=None, gt=0)
    bpm_max: float | None = Field(default=None, gt=0)
    # Also match tracks at half or double tempo inside the range.
    bpm_half_double: bool = False
    energy_min: int | None = Field(default=None, ge=1, le=10)
    energy_max: int | None = Field(default=None, ge=1, le=10)
    genres: list[str] = Field(default_factory=list)  # case-insensitive
    statuses: list[TrackStatus] = Field(default_factory=list)
    quality_issues: bool | None = None  # only tracks with (True) / without (False) flags
    favorites: bool = False  # only tracks that appear in a saved mashup favorite
    playlist_id: int | None = None  # only tracks of this regular playlist
    # Play history (SPEC 13.4): not played in the last N days (never played counts too),
    # played in the last N days, and played at least N times.
    not_played_days: int | None = Field(default=None, ge=1, le=3650)
    played_days: int | None = Field(default=None, ge=1, le=3650)
    min_plays: int | None = Field(default=None, ge=1, le=100000)


class LibraryQuery(RpcModel):
    search: str | None = None
    status: TrackStatus | None = None
    quality_issues: bool | None = None  # only tracks with (True) / without (False) flags
    filter: TrackFilter | None = None
    # Tracks of a playlist (or the matches of a smart playlist); folders are not listable.
    playlist_id: int | None = None
    # The tracks of a play session (SPEC 13.4), a read-only list; "position" = play order.
    session_id: int | None = None
    sort: SortColumn = "added_at"  # "position" only applies to regular playlists and sessions
    descending: bool = True
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=200, ge=1, le=5000)


class CueDot(RpcModel):
    """A cue as the table shows it: a dot in its colour (None: the slot's default colour)."""

    slot: int
    color: str | None = None


class TrackSummary(RpcModel):
    id: int
    path: str
    title: str | None
    artist: str | None
    album: str | None
    genre: str | None
    year: int | None
    duration: float | None
    format: str | None
    bitrate: int | None
    status: TrackStatus
    error: str | None
    error_info: ErrorInfo | None = None
    added_at: str
    artwork_path: str | None
    key_root: int | None
    key_mode: KeyMode | None
    key_confidence: float | None
    bpm: float | None
    energy: int | None
    cue_count: int
    cue_dots: list[CueDot] = Field(default_factory=list)  # by slot
    edited_fields: list[EditableField] = Field(default_factory=list)
    quality_flags: list[QualityFlag] = Field(default_factory=list)
    # The flags the user marked as reviewed; the track needs review while it has others.
    quality_reviewed: list[QualityFlag] = Field(default_factory=list)
    # Play history (SPEC 13.4): the times it was played (the plays in the history, or the
    # counter another program kept if it is higher, plus the ones marked by hand) and when.
    times_played: int = 0
    last_played: str | None = None
    # ReplayGain 2.0 track gain in dB (SPEC 13.6): what brings it to -18 LUFS.
    replaygain_db: float | None = None
    # The key another program left in the file's tags (key tag or leading the comment),
    # shown as a suggestion when the analysis is unsure. Never Tonalia's own.
    tag_key: KeyRef | None = None


class LibraryPage(RpcModel):
    total: int
    items: list[TrackSummary]


SegmentLabel = Literal["intro", "verse", "chorus", "build", "drop", "breakdown", "outro"]
# ``import``: brought from another DJ program (SPEC 13.1); kept on reanalysis like ``user``.
CueSource = Literal["auto", "user", "import"]
HEX_COLOR = r"^#[0-9A-Fa-f]{6}$"


class SegmentInfo(RpcModel):
    start: float
    end: float
    label: SegmentLabel
    energy: float | None = None


class Cue(RpcModel):
    """Cue point: ``label`` of auto cues is a section key (intro, drop, drop2…) that the
    UI translates; user cues carry free text."""

    slot: int = Field(ge=0, le=7)
    position_sec: float = Field(ge=0)
    label: str | None = None
    color: str | None = None
    source: CueSource


MarkerKind = Literal["memory", "loop"]


class Marker(RpcModel):
    """A memory cue or a loop: a place in the track that does not take a hot cue pad."""

    kind: MarkerKind
    position_sec: float = Field(ge=0)
    length_sec: float | None = None  # loops
    label: str | None = None
    color: str | None = None
    source: CueSource


class CueList(RpcModel):
    cues: list[Cue]


class CueSetParams(RpcModel):
    track_id: int
    slot: int = Field(ge=0, le=7)
    position_sec: float = Field(ge=0)
    label: str | None = Field(default=None, max_length=64)
    color: str | None = Field(default=None, pattern=HEX_COLOR)


class CueSlotParams(RpcModel):
    track_id: int
    slot: int = Field(ge=0, le=7)


class CueDeleteResult(RpcModel):
    deleted: bool


class EnergyPoint(RpcModel):
    """Energy of one 8-bar block (SPEC 2.5), drawn over the waveform."""

    start: float
    end: float
    level: float = Field(ge=1, le=10)


class TrackDetail(TrackSummary):
    sample_rate: int | None
    label: str | None
    comment: str | None
    file_hash: str | None
    size: int | None
    analyzed_at: str | None
    analysis_version: str | None
    key_alternatives: list[KeyRef] = Field(default_factory=list)
    key_secondary: KeyRef | None = None
    key_secondary_start: float | None = None
    tuning_hz: float | None = None
    bpm_confidence: float | None = None
    beat_grid: dict[str, Any] | None = None
    energy_curve: list[EnergyPoint] = Field(default_factory=list)
    loudness_lufs: float | None = None
    peak_db: float | None = None
    true_peak_db: float | None = None  # dBTP, 4x oversampled (None: analysed before 13.6)
    clipping_ratio: float | None = None
    cutoff_hz: float | None = None
    silence_start: float | None = None
    silence_end: float | None = None
    waveform_path: str | None = None
    # 0-1: RMS of the voice / RMS of the mix in the main sections (SPEC 2.16). Measured
    # with the stems, or estimated by the model (SPEC 12.3) or the first heuristic.
    vocal_presence: float | None = None
    vocal_source: Literal["heuristic", "model", "stems"] | None = None
    # From the presence (model or stems); unknown with the heuristic.
    vocal_kind: Literal["acapella", "instrumental", "vocal"] | None = None
    segments: list[SegmentInfo] = Field(default_factory=list)
    cues: list[Cue] = Field(default_factory=list)
    # Who made the beatgrid (SPEC 12.4): the analysis, the user's editor or an import;
    # a locked grid is kept when the track is analysed again.
    grid_source: Literal["auto", "user", "import"] = "auto"
    grid_locked: bool = False
    # Brought from another DJ program (SPEC 13.1): its star rating, how many times it was
    # played there, and its memory cues and loops (which have no hot cue pad).
    rating: int | None = None
    play_count: int | None = None
    markers: list[Marker] = Field(default_factory=list)


# ---- beatgrid editor (SPEC 12.4) ----


class GridAnchor(RpcModel):
    """A tempo anchor: beat ``beat`` (counted from the first downbeat, beat 0) is heard at
    ``time`` seconds. Between anchors the beats are spread evenly."""

    beat: int = Field(ge=1)
    time: float


class GridSpec(RpcModel):
    """The grid drawn in the editor: a tempo and a first downbeat, plus anchors for a
    tempo that changes."""

    bpm: float = Field(ge=40, le=300)
    first_downbeat: float
    anchors: list[GridAnchor] = Field(default_factory=list, max_length=4096)


class GridUpdateParams(RpcModel):
    track_id: int
    grid: GridSpec


class GridLockParams(RpcModel):
    track_id: int
    locked: bool


class GridSnapCuesParams(RpcModel):
    track_id: int
    slots: list[int]  # hot cue slots, 0-7


class GridResult(RpcModel):
    track: TrackDetail
    # The user's cues (slots) that no longer sit on a beat of the grid.
    off_beat: list[int]


# ---- cue review (SPEC 12.5) ----

CueVerdict = Literal["ok", "wrong", "missing"]


class CueReviewQueueParams(RpcModel):
    n: int = Field(default=20, ge=1, le=200)
    # Review these tracks (the detail's "Revisar cues"), reviewed or not.
    track_ids: list[int] | None = None


class CueReviewItem(RpcModel):
    track: TrackSummary
    cues: list[Cue]  # the automatic cues, in time order
    segments: list[SegmentInfo]
    bar_seconds: float
    # Verdicts already given, by slot ("0"-"7"), and the places marked as missing a cue.
    verdicts: dict[str, CueVerdict]
    missing: list[float]


class CueSectionStats(RpcModel):
    label: str
    reviewed: int
    wrong: int
    missing: int


class CueReviewReport(RpcModel):
    """How many automatic cues mark a real section change, without titles or paths."""

    analysis_version: str
    tracks: int
    reviewed_cues: int
    correct: int
    accuracy: float | None
    missing: int
    by_section: list[CueSectionStats]


class CueReviewQueue(RpcModel):
    items: list[CueReviewItem]
    report: CueReviewReport


class CueReviewSetParams(RpcModel):
    track_id: int
    verdict: CueVerdict
    slot: int | None = Field(default=None, ge=0, le=7)  # ok / wrong: the cue reviewed
    position_sec: float | None = Field(default=None, ge=0)  # missing: where


class CueReviewSetResult(RpcModel):
    review_id: int
    report: CueReviewReport


class CueReviewDeleteParams(RpcModel):
    review_id: int


class GenreCount(RpcModel):
    name: str
    count: int


class GenreList(RpcModel):
    genres: list[GenreCount]


class KeyCount(RpcModel):
    root: int
    mode: KeyMode
    count: int


class LibraryStats(RpcModel):
    """Live summary of the Analyse view (DESIGN 6.4): how the analysed tracks spread
    over the 24 keys (most frequent first) and the energy levels 1 to 10."""

    total: int
    analysed: int
    keys: list[KeyCount]
    energy: list[int]  # tracks at each level, index 0 = energy 1


class TrackIdParams(RpcModel):
    track_id: int


class TrackIdsParams(RpcModel):
    track_ids: list[int] = Field(min_length=1)


class RemoveResult(RpcModel):
    removed: int


class TrackIdList(RpcModel):
    """The ids of every track a library query lists, unpaged ("Select all")."""

    ids: list[int]


class QualityReviewParams(RpcModel):
    """Mark the quality problems of these tracks as reviewed (or undo that)."""

    track_ids: list[int] = Field(min_length=1)
    reviewed: bool = True


class QualityReviewResult(RpcModel):
    updated: int


class SpectrogramParams(RpcModel):
    track_id: int


class SpectrogramResult(RpcModel):
    """A reduced spectrogram (SPEC 13.5): ``rows`` linear frequency rows from 0 Hz to
    ``max_hz`` (row 0 = lowest) by ``columns`` time columns, one byte per cell (0 = 90 dB
    below the loudest, 255 = the loudest), base64, row after row."""

    track_id: int
    rows: int
    columns: int
    max_hz: float
    duration: float
    data: str
    cutoff_hz: float  # spectral_cutoff_hz: where the spectrum falls 40 dB under its mids
    # The MP3 bitrate whose usual low-pass matches the cut-off (None: high enough).
    likely_kbps: int | None = None
    format: str | None = None
    bitrate: int | None = None
    fake_hq: bool = False  # the file claims high quality and the cut-off says otherwise


# ---- personal energy (SPEC 12.2) ----

EnergyModelName = Literal["default", "personal"]
EnergyImportField = Literal["comment", "grouping", "rating"]
# Other programs keep star ratings in the rating tag, so it is read only when asked.
DEFAULT_ENERGY_IMPORT_FIELDS: tuple[EnergyImportField, ...] = ("comment", "grouping")


class EnergyCalibrationReport(RpcModel):
    """The calibration last applied: rated tracks and MAE before -> after (CV)."""

    tracks: int
    mae_before: float
    mae_after: float
    calibrated_at: str


class EnergyStatus(RpcModel):
    ratings: int
    usable: int  # ratings of tracks analysed with block descriptors (what calibrates)
    needed: int
    model: EnergyModelName
    calibration: EnergyCalibrationReport | None
    histogram: list[int]  # ratings per level 1-10
    needs_reanalysis: int  # tracks analysed before descriptors were stored


class EnergyRatingQueueParams(RpcModel):
    n: int = Field(default=20, ge=1, le=200)


class EnergyQueueItem(RpcModel):
    track: TrackSummary
    start: float  # seconds: the 20 s excerpt from the drop
    energy: int  # the level the active model gives it


class EnergyRatingQueue(RpcModel):
    items: list[EnergyQueueItem]
    status: EnergyStatus


class EnergyRateParams(RpcModel):
    """Rate a track 1-10 (``null`` removes the rating)."""

    track_id: int
    rating: int | None = Field(ge=1, le=10)


class EnergyCalibrateParams(RpcModel):
    """Fit the model to the ratings; ``apply`` makes it the active one."""

    apply: bool = False


class EnergyCalibrateResult(RpcModel):
    tracks: int
    mae_before: float  # the default model on the rated tracks
    mae_after: float  # the calibrated model on tracks it was not fitted on (5-fold CV)
    applied: bool
    updated: int  # tracks whose energy was recomputed
    status: EnergyStatus


class EnergyRevertResult(RpcModel):
    updated: int
    status: EnergyStatus


class EnergyImportPreviewParams(RpcModel):
    """Find levels already written in the tags: ``{n}`` is the level in each pattern."""

    patterns: list[str] = Field(default_factory=lambda: ["Energy {n}", "E{n}", "{n} - ", "{n}"])
    fields: list[EnergyImportField] = Field(
        default_factory=lambda: list(DEFAULT_ENERGY_IMPORT_FIELDS)
    )

    @field_validator("fields")
    @classmethod
    def _check_fields(cls, value: list[EnergyImportField]) -> list[EnergyImportField]:
        if not value:
            raise ValueError("choose at least one field")
        return value

    @field_validator("patterns")
    @classmethod
    def _check_patterns(cls, value: list[str]) -> list[str]:
        if not value or len(value) > 20:
            raise ValueError("between 1 and 20 patterns")
        for pattern in value:
            if pattern.count("{n}") != 1 or len(pattern) > 40:
                raise ValueError("each pattern needs exactly one {n} and at most 40 characters")
        return value


class EnergyImportItem(RpcModel):
    track_id: int
    title: str | None
    artist: str | None
    field: EnergyImportField
    text: str
    rating: int
    existing: int | None  # the rating already stored


class EnergyImportPreview(RpcModel):
    items: list[EnergyImportItem]
    scanned: int
    written_by_tonalia: int  # Tonalia's own energy tags, left out
    unreadable: int


class EnergyImportRating(RpcModel):
    track_id: int
    rating: int = Field(ge=1, le=10)


class EnergyImportParams(RpcModel):
    items: list[EnergyImportRating]
    overwrite: bool = False  # replace ratings the user gave by ear


class EnergyImportResult(RpcModel):
    stored: int
    status: EnergyStatus


# ---- personal key calibration ----


class KeyTagsReadResult(RpcModel):
    """Reading the key in every file's tags again (``keyPersonal.readTags``)."""

    scanned: int
    found: int  # tracks that now have a tag key
    written_by_tonalia: int  # tracks whose only key in the tags was Tonalia's own
    unreadable: int


KeyConfusion = Literal["correct", "fifth", "relative", "parallel", "other"]


class KeyAgreement(RpcModel):
    """Analysed keys against the keys in the tags."""

    tracks: int
    exact: float  # 0-1, same key
    mirex: float  # 0-1, MIREX weighting (fifth 0.5, relative 0.3, parallel 0.2)
    confusions: dict[KeyConfusion, int]


class KeyCalibrationReport(RpcModel):
    """The calibration last applied: agreement before -> after (5-fold CV)."""

    tracks: int
    before: KeyAgreement
    after: KeyAgreement
    calibrated_at: str


class KeyPersonalStatus(RpcModel):
    references: int  # tracks with a key in their tags and stored evidence
    needed: int
    model: EnergyModelName
    calibration: KeyCalibrationReport | None


class KeyComparison(RpcModel):
    with_tag_key: int  # tracks whose tags carry a key
    needs_reanalysis: int  # of those, analysed before the key evidence was kept
    protected: int  # of those, keys edited by hand or imported (left out)
    agreement: KeyAgreement
    in_candidates: int  # tag key is the analysed key or one of its two alternatives
    status: KeyPersonalStatus


class KeyCalibrateParams(RpcModel):
    """Fit the key decision to the tags; ``apply`` makes it active if it improves."""

    apply: bool = False


class KeyCalibrateResult(RpcModel):
    tracks: int
    before: KeyAgreement  # the shipped decision
    after: KeyAgreement  # the calibrated one, on tracks it was not fitted on
    improves: bool
    applied: bool
    updated: int  # tracks whose key was decided again
    status: KeyPersonalStatus


class KeyRevertResult(RpcModel):
    updated: int
    status: KeyPersonalStatus


class TrackUpdateParams(RpcModel):
    """Manual edit. Only the fields present are changed; ``null`` clears the value."""

    track_id: int
    key: KeyRef | None = None
    bpm: float | None = Field(default=None, gt=0, le=400)
    energy: int | None = Field(default=None, ge=1, le=10)


CommentPosition = Literal["before", "after", "replace"]


class TagOptions(RpcModel):
    """What to write into the files (SPEC 2.9). ``notation``/``bpm_decimals`` default to
    the user's settings when omitted."""

    write_key: bool = True
    write_bpm: bool = True
    write_comment: bool = True
    comment_template: str = Field(default="{key} - Energy {energy}", max_length=200)
    comment_position: CommentPosition = "before"
    energy_in_grouping: bool = False
    energy_in_rating: bool = False
    # ReplayGain 2.0 (SPEC 13.6): REPLAYGAIN_TRACK_GAIN / _PEAK. Off unless asked for.
    write_replaygain: bool = False
    notation: Notation | None = None
    bpm_decimals: int | None = Field(default=None, ge=0, le=2)


DEFAULT_PROMO_PHRASES = [
    "Free Download",
    "Free DL",
    "Exclusive",
    "Promo Only",
    "Promo",
    "Out Now",
    "Buy Now",
    "Support",
    "Preview",
]


class CleanRules(RpcModel):
    """Tag cleaning rules (SPEC 2.10), each one can be switched off."""

    remove_urls: bool = True
    remove_promo: bool = True
    promo_phrases: list[str] = Field(
        default_factory=lambda: list(DEFAULT_PROMO_PHRASES), max_length=200
    )
    remove_track_numbers: bool = True
    remove_original_mix: bool = False
    collapse_spaces: bool = True
    fix_caps: bool = False
    normalize_feat: bool = True
    feat_position: Literal["title", "artist", "keep"] = "title"
    unify_separators: bool = False
    artist_separator: Literal[", ", " & ", "; ", " / "] = ", "


TagField = Literal[
    "key",
    "bpm",
    "comment",
    "grouping",
    "rating",
    "title",
    "artist",
    "album",
    "genre",
    "year",
    "label",
    "replaygain_track_gain",
    "replaygain_track_peak",
]
EditableTag = Literal["title", "artist", "album", "genre", "year", "label", "comment", "grouping"]


class TagChange(RpcModel):
    field: TagField
    before: str | None
    after: str


class TagPreviewItem(RpcModel):
    track_id: int
    path: str
    changes: list[TagChange]
    error: str | None = None
    error_info: ErrorInfo | None = None


class TagPreview(RpcModel):
    items: list[TagPreviewItem]


class TagPreviewParams(RpcModel):
    track_ids: list[int] = Field(min_length=1, max_length=5000)
    options: TagOptions | None = None  # defaults to the saved template (settings)


class TagWriteParams(TagPreviewParams):
    pass


class CleanParams(RpcModel):
    track_ids: list[int] = Field(min_length=1, max_length=5000)
    rules: CleanRules = Field(default_factory=CleanRules)


class EditParams(RpcModel):
    """Mass edit: the same value for every track ("" clears the field)."""

    track_ids: list[int] = Field(min_length=1, max_length=5000)
    values: dict[EditableTag, str] = Field(min_length=1)


class TagUndoParams(RpcModel):
    batch_id: str = Field(min_length=1, max_length=64)


class TagWriteResult(RpcModel):
    batch_id: str
    written: int = 0
    unchanged: int = 0
    failed: list[FailedPath] = Field(default_factory=list)


class TagUndoResult(RpcModel):
    batch_id: str
    restored: int = 0
    skipped: list[FailedPath] = Field(default_factory=list)


class TagHistoryParams(RpcModel):
    limit: int = Field(default=50, ge=1, le=500)


class TagBatchInfo(RpcModel):
    """One write in the history: analysis results, cleaning, bulk edit or Serato markers."""

    batch_id: str
    kind: str
    created_at: str
    written: int
    undone_at: str | None = None
    undoable: int = 0
    fields: list[str] = Field(default_factory=list)
    titles: list[str] = Field(default_factory=list)


class TagHistory(RpcModel):
    items: list[TagBatchInfo] = Field(default_factory=list)


def _folders(value: list[str]) -> list[str]:
    """Absolute, without repeats, in the given order."""
    out: list[str] = []
    for raw in value:
        folder = raw.strip()
        if not PurePath(folder).is_absolute() and not PureWindowsPath(folder).is_absolute():
            raise ValueError(f"not an absolute folder: {raw}")
        if folder not in out:
            out.append(folder)
    return out


def _optional_folder(value: str) -> str:
    """An absolute folder, or "" for none."""
    folder = value.strip()
    return _folders([folder])[0] if folder else ""


# DESIGN 2.5 / SPEC 2.6: the default cue colour of each section type, in this order:
# intro, build, drop, breakdown, second build, second drop, verse/vocal, outro.
DEFAULT_CUE_COLORS = [
    "#4CC3FF", "#3DDC97", "#FF5F8A", "#FFB547", "#9D8CFF", "#FF7A3D", "#E0A4EE", "#8A879E",
]  # fmt: skip
MIN_BPM_LIMIT = 40.0
MAX_BPM_LIMIT = 250.0
MIN_BPM_SPAN = 20.0
HEX_COLOR = r"^#[0-9A-Fa-f]{6}$"


def _bpm_range(value: list[float]) -> list[float]:
    """SPEC 2.4: the tempo search range; wide enough to choose between half and double."""
    if len(value) != 2:
        raise ValueError("bpmRange needs [min, max]")
    lo, hi = float(value[0]), float(value[1])
    if not MIN_BPM_LIMIT <= lo < hi <= MAX_BPM_LIMIT:
        raise ValueError(f"bpmRange must be within {MIN_BPM_LIMIT:g} to {MAX_BPM_LIMIT:g}")
    if hi - lo < MIN_BPM_SPAN:
        raise ValueError(f"bpmRange must span at least {MIN_BPM_SPAN:g} BPM")
    return [lo, hi]


CueColor = Annotated[str, Field(pattern=HEX_COLOR)]


# ---- import policy (SPEC 13.1; the rest of the import types are below) ----

# What each field does when the track is already in Tonalia: keep Tonalia's (the field is
# not imported), take the imported value, or only fill what Tonalia does not have yet.
ImportFieldPolicy = Literal["keep", "take", "fill"]


class ImportPolicy(RpcModel):
    """Per-field conflict policy. By default nothing Tonalia already has is replaced; a
    hot cue counts as empty while it is an automatic one (DJ programs' hot cues are the
    DJ's), and data marked ``user`` is only replaced by ``take``."""

    cues: ImportFieldPolicy = "fill"
    grid: ImportFieldPolicy = "fill"
    key: ImportFieldPolicy = "fill"
    bpm: ImportFieldPolicy = "fill"
    rating: ImportFieldPolicy = "fill"
    play_count: ImportFieldPolicy = "fill"
    comment: ImportFieldPolicy = "fill"


class Settings(RpcModel):
    notation: Notation = "alphanumeric"
    bpm_decimals: int = Field(default=2, ge=0, le=2)
    cue_count: int = Field(default=8, ge=0, le=8)
    # SPEC 2.4 / 2.14: tempo search range, analysis processes (0 = cores - 1), cue palette.
    bpm_range: list[float] = Field(default_factory=lambda: [70.0, 180.0])
    analysis_workers: int = Field(default=0, ge=0, le=64)
    cue_colors: list[CueColor] = Field(
        default_factory=lambda: list(DEFAULT_CUE_COLORS), min_length=8, max_length=8
    )
    tag_options: TagOptions = Field(default_factory=TagOptions)
    # Absolute folders whose new tracks are imported and analysed automatically.
    watched_folders: list[str] = Field(default_factory=list)
    # "Rápido" by default: the only model that separates 4 min in < 60 s on Apple Silicon.
    stem_model: StemModel = "htdemucs"
    stem_device: StemDevice = "auto"
    # Stem export (SPEC 2.16): the DAW project folder ("" = not set), format and names.
    daw_folder: str = ""
    stem_export_format: StemExportFormat = "wav"
    stem_export_template: str = Field(default=DEFAULT_STEM_TEMPLATE, min_length=1, max_length=200)
    # Look for a new version on GitHub Releases at start-up (SPEC 0.2: optional).
    check_updates: bool = True
    # How imports from DJ programs settle conflicts (SPEC 13.1).
    import_policy: ImportPolicy = Field(default_factory=ImportPolicy)
    # Leave out of the set builder and the Pro ideas the tracks played in the last N days
    # (SPEC 13.4); 0 = off.
    history_avoid_days: int = Field(default=0, ge=0, le=3650)
    mix_point_style: MixPointStyle = "intro_outro"  # SPEC 14.1

    @field_validator("watched_folders")
    @classmethod
    def _check_folders(cls, value: list[str]) -> list[str]:
        return _folders(value)

    @field_validator("bpm_range")
    @classmethod
    def _check_bpm_range(cls, value: list[float]) -> list[float]:
        return _bpm_range(value)

    @field_validator("daw_folder")
    @classmethod
    def _check_daw_folder(cls, value: str) -> str:
        return _optional_folder(value)


class SettingsUpdate(RpcModel):
    notation: Notation | None = None
    bpm_decimals: int | None = Field(default=None, ge=0, le=2)
    cue_count: int | None = Field(default=None, ge=0, le=8)
    bpm_range: list[float] | None = None
    analysis_workers: int | None = Field(default=None, ge=0, le=64)
    cue_colors: list[CueColor] | None = Field(default=None, min_length=8, max_length=8)

    @field_validator("bpm_range")
    @classmethod
    def _check_bpm_range(cls, value: list[float] | None) -> list[float] | None:
        return None if value is None else _bpm_range(value)

    @field_validator("cue_colors")
    @classmethod
    def _upper_colors(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else [c.upper() for c in value]

    tag_options: TagOptions | None = None
    watched_folders: list[str] | None = None
    stem_model: StemModel | None = None
    stem_device: StemDevice | None = None
    daw_folder: str | None = None  # "" clears it
    stem_export_format: StemExportFormat | None = None
    stem_export_template: str | None = Field(default=None, min_length=1, max_length=200)
    check_updates: bool | None = None
    import_policy: ImportPolicy | None = None
    history_avoid_days: int | None = Field(default=None, ge=0, le=3650)
    mix_point_style: MixPointStyle | None = None

    @field_validator("watched_folders")
    @classmethod
    def _check_folders(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else _folders(value)

    @field_validator("daw_folder")
    @classmethod
    def _check_daw_folder(cls, value: str | None) -> str | None:
        return None if value is None else _optional_folder(value)


# ---- analysis ----


class AnalysisStartParams(RpcModel):
    """Tracks to analyse; by default every pending track (and errored ones on retry)."""

    track_ids: list[int] | None = None
    include_errors: bool = False


class AnalysisStarted(RpcModel):
    job_id: str | None
    queued: int


class AnalysisSummary(RpcModel):
    analyzed: int = 0
    failed: int = 0
    cancelled: int = 0


class AnalysisTrackDone(RpcModel):
    """Payload of the ``analysis.trackDone`` event."""

    track_id: int
    status: TrackStatus
    error: str | None = None
    error_info: ErrorInfo | None = None


class JobStartedEvent(RpcModel):
    """Payload of ``job.started``: a job the engine started on its own (e.g. analysis
    chained after an import)."""

    job_id: str
    kind: str


# ---- playlists (SPEC 2.11) ----

PLAYLIST_NAME_MAX = 200
EMOJI_MAX = 16


class PlaylistNode(RpcModel):
    id: int
    parent_id: int | None
    name: str
    emoji: str | None
    is_folder: bool
    sort_order: int
    smart: TrackFilter | None  # set for smart playlists
    track_count: int  # regular: entries; smart: current matches; folder: 0


class PlaylistTree(RpcModel):
    """Every playlist and folder, parents before children, siblings in order."""

    playlists: list[PlaylistNode]


class PlaylistCreateParams(RpcModel):
    parent_id: int | None = None
    name: str = Field(min_length=1, max_length=PLAYLIST_NAME_MAX)
    emoji: str | None = Field(default=None, max_length=EMOJI_MAX)
    is_folder: bool = False
    smart: TrackFilter | None = None


class PlaylistUpdateParams(RpcModel):
    playlist_id: int
    name: str | None = Field(default=None, min_length=1, max_length=PLAYLIST_NAME_MAX)
    emoji: str | None = Field(default=None, max_length=EMOJI_MAX)  # "" removes it
    smart: TrackFilter | None = None


class PlaylistIdParams(RpcModel):
    playlist_id: int


class PlaylistMoveParams(RpcModel):
    playlist_id: int
    parent_id: int | None = None
    index: int = Field(ge=0)  # position among the new siblings


class PlaylistDeleteResult(RpcModel):
    deleted: int  # the playlist plus everything nested in it


class PlaylistTracksParams(RpcModel):
    playlist_id: int
    track_ids: list[int] = Field(min_length=1)
    # Insert before this position (0-based); None appends. For reorder, the position in
    # the list once the moved tracks are taken out.
    index: int | None = Field(default=None, ge=0)


class PlaylistTracksResult(RpcModel):
    changed: int  # tracks added, removed or moved
    track_count: int


class M3UImportParams(RpcModel):
    path: str
    parent_id: int | None = None


class M3UImportResult(RpcModel):
    playlist: PlaylistNode
    matched: int  # entries already in the library
    imported: int  # files added to the library by this import
    missing: list[str]  # entries that point to no readable audio file


class M3UExportParams(RpcModel):
    playlist_id: int
    path: str  # .m3u or .m3u8
    relative: bool = False  # paths relative to the playlist file's folder


class M3UExportResult(RpcModel):
    path: str
    written: int
    backup_path: str | None  # previous file at ``path``, kept before overwriting


# ---- export to DJ software (SPEC 2.12) ----

ExportLanguage = Literal["es", "en"]
ExportWarningCode = Literal[
    "missing_file", "not_analyzed", "no_beatgrid", "unsupported_format", "app_running",
    "not_in_collection",  # Engine DJ: the track must be imported in Engine first
]  # fmt: skip


class ExportOptions(RpcModel):
    simulate: bool = True  # report what would change without writing anything
    path: str | None = None  # destination file (default: the target's usual place)
    track_ids: list[int] | None = None  # None = the whole library
    # Only these playlists (a folder brings what is inside it) and their tracks; the
    # playlist tree written is just these nodes. Overrides ``track_ids``.
    playlist_ids: list[int] | None = None
    include_playlists: bool = True
    cues: bool = True
    colors: bool = True
    beatgrid: bool = True
    key: bool = True
    # Rekordbox: also write each hot cue as a memory cue.
    memory_cues: bool = False
    # Traktor: the gain (LOUDNESS) its auto gain uses, replacing Traktor's own (SPEC 13.6).
    gain: bool = False
    # Rekordbox and Traktor: "Mix in" / "Mix out" as cues without a pad (SPEC 14.1).
    mix_points: bool = False
    notation: Notation = "classical"  # how the key is written (Rekordbox reads classical)
    language: ExportLanguage = "en"  # names of automatic cues


class ExportWarning(RpcModel):
    code: ExportWarningCode
    track_id: int | None = None
    path: str | None = None


# unchanged: the destination already had exactly this (Serato cues already in the file)
ExportAction = Literal["exported", "updated", "added", "unchanged"]
EXPORT_ITEMS_MAX = 1000


class ExportItem(RpcModel):
    track_id: int
    title: str
    action: ExportAction  # exported (new file), updated or added (existing collection)
    cues: int


class CollectionStatus(RpcModel):
    """Where a DJ program keeps its collection, and whether it is running."""

    collection_path: str | None  # found automatically, if any
    running: bool


class ExportResult(RpcModel):
    target: str
    simulated: bool
    path: str
    tracks: int
    cues: int
    playlists: int
    skipped: int  # tracks left out (unsupported format)
    warnings: list[ExportWarning]
    backup_path: str | None
    # Exports written into the audio files (Serato) are a tag batch: tags.undo reverts it.
    batch_id: str | None = None
    # Per-track detail (the first EXPORT_ITEMS_MAX; ``tracks`` has the full count).
    items: list[ExportItem] = Field(default_factory=list)


# ---- import from DJ software (SPEC 13.1) ----

ImportSource = Literal["rekordbox", "traktor", "serato", "virtualdj", "engine_dj"]
ImportField = Literal["cues", "grid", "key", "bpm", "rating", "play_count", "comment"]
ImportMatch = Literal["path", "hash", "map", "added"]
ImportWarningCode = Literal[
    "app_running",  # the program is open: a copy of its collection was read
    "own_folder_skipped",  # the "Tonalia" folder written by a Tonalia export is left out
    "unreadable_file",  # a file (Serato tags) or a track (Engine DJ data) that could not be read
]
IMPORT_ITEMS_MAX = 1000


class PathMap(RpcModel):
    """Paths starting with ``from_`` are looked for under ``to`` (another drive letter,
    another volume, a moved folder)."""

    from_: str = Field(alias="from", min_length=1, max_length=4096)
    to: str = Field(min_length=1, max_length=4096)
    tracks: int = 0  # in a report: how many tracks it matched

    @field_validator("from_", "to")
    @classmethod
    def _plain_path(cls, value: str) -> str:
        parts = [p for p in value.replace("\\", "/").split("/") if p]
        if "\x00" in value or ".." in parts:
            raise ValueError("a mapping is a folder without '..'")
        return value


class ImportOptions(RpcModel):
    source: ImportSource
    # The collection to read: rekordbox.xml, collection.nml, the _Serato_ folder,
    # database.xml or m.db (default: where the program keeps it).
    path: str | None = Field(default=None, max_length=4096)
    policy: ImportPolicy | None = None  # None = the one in Settings
    # None = the mappings the preview detects; [] = none.
    path_maps: list[PathMap] | None = None
    playlists: bool = True
    # Add the tracks that are on disk but not in Tonalia yet (they are then analysed).
    add_missing: bool = False
    language: ExportLanguage = "en"  # name of the "Imported from …" folder

    @field_validator("path")
    @classmethod
    def _no_nul(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:
            raise ValueError("path contains a NUL character")
        return value

    @field_validator("path_maps")
    @classmethod
    def _few_maps(cls, value: list[PathMap] | None) -> list[PathMap] | None:
        if value is not None and len(value) > 8:  # the preview proposes at most 8
            raise ValueError("at most 8 path mappings")
        return value


class ImportSourceStatus(RpcModel):
    source: ImportSource
    path: str | None  # found automatically
    running: bool


class ImportSources(RpcModel):
    sources: list[ImportSourceStatus]


class ImportChange(RpcModel):
    track_id: int | None  # None for a track that is only added on apply
    title: str
    field: ImportField
    before: str | None
    after: str | None
    # Tonalia had a different value that the policy replaces (``user`` = edited by hand).
    conflict: bool = False
    user: bool = False


class ImportUnmatched(RpcModel):
    path: str
    title: str | None
    artist: str | None
    on_disk: bool  # can be added to the library


class ImportWarning(RpcModel):
    code: ImportWarningCode
    path: str | None = None


class ImportFieldCount(RpcModel):
    field: ImportField
    changes: int
    conflicts: int  # replacing a different value Tonalia had
    kept: int  # left as Tonalia had them (policy keep, or Tonalia's value wins)


class ImportReport(RpcModel):
    source: ImportSource
    simulated: bool
    path: str
    batch_id: str | None = None
    tracks: int  # in the collection
    matched: dict[str, int]  # by ImportMatch
    new: int  # on disk, not in Tonalia
    missing: int  # not found on disk
    added: int = 0
    path_maps: list[PathMap] = Field(default_factory=list)
    fields: list[ImportFieldCount] = Field(default_factory=list)
    cues: int  # hot cues imported
    markers: int  # memory cues and loops imported
    playlists: int
    folder: str | None = None  # "Imported from …"
    warnings: list[ImportWarning] = Field(default_factory=list)
    # The first IMPORT_ITEMS_MAX of each list; the counts above are complete.
    changes: list[ImportChange] = Field(default_factory=list)
    unmatched: list[ImportUnmatched] = Field(default_factory=list)


class ImportUndoParams(RpcModel):
    batch_id: str


class ImportUndoResult(RpcModel):
    batch_id: str
    tracks: int  # whose imported data went back
    removed: int  # tracks the import had added, removed again
    skipped: int  # fields changed since the import, left as they are now


class ImportBatch(RpcModel):
    batch_id: str
    source: ImportSource
    created_at: str
    undone_at: str | None
    path: str
    tracks: int
    cues: int
    playlists: int
    added: int


class ImportHistory(RpcModel):
    batches: list[ImportBatch]


# ---- take a library from one DJ program to another (SPEC 13.2) ----

# What does not survive the trip, worked out from what Tonalia writes for each target
# (docs/compatibility.md → «Llevar de un programa a otro»).
ConvertLossCode = Literal[
    "cue_colors",  # the target keeps no cue colours (Traktor, VirtualDJ)
    "cue_colors_palette",  # each colour becomes the closest of a fixed palette (Serato)
    "variable_tempo",  # a grid with tempo changes is written as one tempo
    "beatgrid",  # the export does not write grids (Serato)
    "key_bpm_tags",  # the target reads key and BPM from the file's tags (Serato)
    "markers",  # memory cues and loops: no export writes them yet
    "rating",
    "play_count",
    "comment",  # a comment brought from the source (only rekordbox.xml carries one)
    "not_in_tonalia",  # tracks of the collection Tonalia cannot reach (not found / not added)
]


class ConvertOptions(RpcModel):
    source: ImportSource
    target: ImportSource
    # The source collection (default: where the program keeps it) and the destination
    # (default: the target's usual place; Serato writes into the audio files).
    source_path: str | None = Field(default=None, max_length=4096)
    target_path: str | None = Field(default=None, max_length=4096)
    # None = what the source program has wins (the point of the trip); data marked
    # ``user`` in Tonalia is replaced too, and undoing the import puts it back.
    policy: ImportPolicy | None = None
    path_maps: list[PathMap] | None = None  # as in ImportOptions
    playlists: bool = True
    add_missing: bool = False
    language: ExportLanguage = "en"

    @model_validator(mode="after")
    def _two_programs(self) -> "ConvertOptions":
        if self.source == self.target:
            raise ValueError("source and target must be different programs")
        for path in (self.source_path, self.target_path):
            if path is not None and "\x00" in path:
                raise ValueError("path contains a NUL character")
        if self.path_maps is not None and len(self.path_maps) > 8:
            raise ValueError("at most 8 path mappings")
        return self


class ConvertLoss(RpcModel):
    code: ConvertLossCode
    tracks: int  # tracks affected
    items: int = 0  # cues or markers affected, when there can be several per track


class ConvertReport(RpcModel):
    source: ImportSource
    target: ImportSource
    simulated: bool
    import_report: ImportReport  # the import into Tonalia (its batch_id undoes it)
    export_result: ExportResult  # the export to the target (backup, warnings)
    losses: list[ConvertLoss]  # only the ones that affect something


# ---- play history (SPEC 13.4) ----

PlaySource = Literal["import", "manual"]
HistoryWarningCode = Literal[
    "app_running",  # the program is open: a copy of its history was read
    "unreadable_file",  # a history file that could not be read
    "no_history",  # the folder or file has no history in it
]


class HistorySourceStatus(RpcModel):
    source: ImportSource
    path: str | None  # where its history was found (None: not found, choose it)
    running: bool = False


class HistorySources(RpcModel):
    sources: list[HistorySourceStatus]


class HistoryImportParams(RpcModel):
    source: ImportSource
    # A history folder or file, or the program's collection (its history is looked for
    # next to it); None = where the program keeps it.
    path: str | None = Field(default=None, max_length=4096)

    @field_validator("path")
    @classmethod
    def _plain_path(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:
            raise ValueError("a path cannot contain NUL")
        return value


class HistoryWarning(RpcModel):
    code: HistoryWarningCode
    path: str | None = None


class HistoryImportResult(RpcModel):
    source: ImportSource
    path: str
    sessions: int  # sessions read
    new_sessions: int  # not imported before (the others are brought up to date)
    plays: int  # plays of tracks in the library
    tracks: int  # different tracks of the library among them
    unmatched: int  # plays of files that are not in the library
    unmatched_paths: list[str] = Field(default_factory=list)  # the first ones
    warnings: list[HistoryWarning] = Field(default_factory=list)


class PlaySession(RpcModel):
    id: int
    program: ImportSource | None  # None: marked by hand in Tonalia
    source: PlaySource
    name: str | None
    started_at: str  # ISO 8601, UTC
    ended_at: str | None
    tracks: int


class HistoryQuery(RpcModel):
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=200, ge=1, le=2000)


class HistoryList(RpcModel):
    total: int  # sessions
    plays: int  # plays in all of them
    # Tracks with at least one play (history, marked by hand or another program's
    # counter): the table shows its play columns when there is any.
    played_tracks: int = 0
    sessions: list[PlaySession]


class HistoryMarkParams(RpcModel):
    """Mark tracks (a selection, or a playlist or set in its order) as played on a day."""

    track_ids: list[int] = Field(default_factory=list, max_length=5000)
    playlist_id: int | None = None
    # A day (YYYY-MM-DD, local) or a moment (ISO 8601); None = now.
    played_at: str | None = Field(default=None, max_length=40)
    name: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _something(self) -> "HistoryMarkParams":
        if not self.track_ids and self.playlist_id is None:
            raise ValueError("mark tracks or a playlist")
        return self


class HistoryMarkResult(RpcModel):
    session_id: int
    plays: int


class HistorySessionParams(RpcModel):
    session_id: int


class HistoryDeleteResult(RpcModel):
    session_id: int
    plays: int


# ---- duplicates (SPEC 13.3) ----

DuplicateKind = Literal["identical", "audio", "version"]
# Why the proposed copy is the best one (the first criterion where it wins).
DuplicateReason = Literal["lossless", "bitrate", "quality", "cues", "playlists", "first_added"]
DuplicateAction = Literal["keep_all", "distinct", "merge"]


class DuplicateScanOptions(RpcModel):
    full: bool = False  # recompute every fingerprint, not only the missing or stale ones


class DuplicateScanResult(RpcModel):
    tracks: int
    fingerprinted: int  # fingerprints computed by this scan
    unreadable: int  # files that could not be decoded
    groups: int  # groups waiting for a decision
    seconds: float


class DuplicateMember(RpcModel):
    track_id: int
    title: str | None
    artist: str | None
    path: str
    format: str | None
    bitrate: int | None  # kbps
    duration: float | None
    size: int | None
    quality_issues: int  # quality warnings not marked as reviewed
    cues: int
    own_cues: int  # the user's and the imported ones (they move to the copy kept)
    playlists: int


class DuplicateGroup(RpcModel):
    group_id: str
    kind: DuplicateKind
    members: list[DuplicateMember]
    proposed: int  # the track to keep
    reason: DuplicateReason
    reason_best: str | None = None  # e.g. "320" (kbps), "FLAC"
    reason_other: str | None = None  # the runner-up's value
    resolution: DuplicateAction | None = None


class DuplicateList(RpcModel):
    groups: list[DuplicateGroup]  # waiting for a decision
    resolved: int
    last_scan: str | None
    fingerprinted: int
    tracks: int


class DuplicateResolveParams(RpcModel):
    group_id: str
    action: DuplicateAction
    keep_track_id: int | None = None  # merge: the copy kept (default: the proposed one)
    trash: bool = False  # merge: move the other files to the system trash


class DuplicateResolveResult(RpcModel):
    action: DuplicateAction
    merge_id: str | None = None
    kept: int | None = None
    removed: int = 0  # tracks removed from the library
    trashed: int = 0
    trash_failed: list[str] = Field(default_factory=list)


class DuplicateUndoParams(RpcModel):
    merge_id: str


class DuplicateUndoResult(RpcModel):
    merge_id: str
    restored: int


# ---- stems (SPEC 2.16) ----


class StemModelStatus(RpcModel):
    model: StemModel
    installed: bool
    total_bytes: int  # size of the model's weight files
    missing_bytes: int  # still to download
    # Processing time per minute of audio on the device the stem_device setting picks:
    # measured here, else estimated from the other model's time (None before any run).
    seconds_per_minute: float | None = None
    estimate_measured: bool = False


class StemsCacheInfo(RpcModel):
    bytes: int
    tracks: int


GpuRuntimeState = Literal["not_installed", "installed", "active", "failed", "driver_too_old"]


class GpuInfo(RpcModel):
    name: str
    driver: str


class GpuRuntimeStatus(RpcModel):
    """Optional CUDA build of PyTorch for stems on Windows (SPEC 11.2)."""

    gpu: GpuInfo
    # installed = ready for the next start; active = this engine uses it; failed = the check
    # after installing (or loading it) failed, so the CPU is used.
    state: GpuRuntimeState
    total_bytes: int  # download size
    downloaded_bytes: int  # partial download kept to resume
    installed_bytes: int  # disk used once installed
    min_driver: str | None = None  # for driver_too_old
    # Installed or removed, but this engine keeps the PyTorch it loaded until Tonalia restarts.
    restart_required: bool = False
    detail: str | None = None  # why it failed (technical)


class StemsStatus(RpcModel):
    models: list[StemModelStatus]
    # Accelerator "auto" would use on this machine (None = CPU only).
    accelerator: Literal["mps", "cuda"] | None
    cache: StemsCacheInfo
    # None = not offered (not Windows, or no compatible NVIDIA GPU).
    gpu_runtime: GpuRuntimeStatus | None = None


class StemModelParams(RpcModel):
    model: StemModel


class StemModelDownloaded(RpcModel):
    model: StemModel
    downloaded_bytes: int


class StemsSeparateParams(RpcModel):
    track_ids: list[int] = Field(min_length=1)
    model: StemModel | None = None  # default: the stem_model setting


class StemFailure(RpcModel):
    track_id: int
    error: str
    error_info: ErrorInfo | None = None


class StemsSeparateResult(RpcModel):
    model: StemModel
    device: str
    separated: list[int]
    cached: list[int]  # already separated (cache hit)
    failed: list[StemFailure]
    # The GPU failed and the remaining tracks were separated on the CPU (technical reason).
    gpu_fallback: str | None = None


class StemSet(RpcModel):
    track_id: int
    model: StemModel
    vocals: str
    drums: str
    bass: str
    other: str
    instrumental: str
    created_at: str


class StemsGetParams(RpcModel):
    track_id: int
    model: StemModel | None = None  # default: the stem_model setting


class StemsGetResult(RpcModel):
    stems: StemSet | None


# ---- render (SPEC 2.15 and 2.16) ----

RenderSource = Literal["mix", "vocals", "drums", "bass", "other", "instrumental"]


class RenderSpec(RpcModel):
    """A processed version of a track: segment, stem, pitch and tempo."""

    track_id: int
    source: RenderSource = "mix"  # the full track or one of its stems
    model: StemModel | None = None  # stems only; default: the stem_model setting
    start: float = Field(default=0.0, ge=0)  # seconds in the original track
    duration: float | None = Field(default=None, gt=0)  # seconds; None = to the end
    semitones: float = Field(default=0.0, ge=-12, le=12)
    target_bpm: float | None = Field(default=None, gt=0)  # None = original tempo


class RenderResult(RpcModel):
    path: str  # WAV, 44.1 kHz, 24-bit stereo, in the render cache
    sample_rate: int
    frames: int
    duration: float  # seconds of the rendered file
    bpm: float | None  # tempo of the rendered audio
    time_ratio: float  # rendered duration / original duration
    # First downbeat of the rendered audio, in samples from its start (None without beatgrid).
    first_downbeat: int | None
    cached: bool


# ---- render a set to audio (SPEC 14.2) ----

RenderSetFormat = Literal["wav", "flac", "mp3"]


class RenderSetItem(RpcModel):
    track_id: int
    shift: int = Field(default=0, ge=-6, le=6)  # the set's key change for this track


class RenderSetParams(RpcModel):
    items: list[RenderSetItem] = Field(default_factory=list, max_length=500)
    playlist_id: int | None = None  # instead of items: a playlist in its order
    path: str | None = None  # where to write the set (not needed for a preview)
    format: RenderSetFormat = "wav"
    # native: every track at its BPM, ramping in the transitions; fixed: one BPM throughout
    tempo: Literal["native", "fixed"] = "native"
    fixed_bpm: float | None = Field(default=None, ge=60, le=200)  # None: the first track's
    apply_shifts: bool = True
    bass_swap: bool = False
    overlap_bars: Literal[8, 16, 32] = 32
    style: MixPointStyle | None = None  # None: the setting
    normalize: bool = True  # each track at its ReplayGain first
    target_lufs: float = Field(default=-14.0, ge=-30, le=-6)
    chapters: bool = False  # FLAC and MP3
    # Render only transition i (track i into i+1) with 8 bars either side, to listen to it.
    preview_transition: int | None = Field(default=None, ge=0)


class RenderSetTrack(RpcModel):
    track_id: int
    title: str
    artist: str | None
    start: float  # seconds in the file where the track comes in


class RenderSetResult(RpcModel):
    path: str
    txt_path: str | None
    cue_path: str | None
    format: RenderSetFormat
    duration: float
    tracks: list[RenderSetTrack]
    loudness_lufs: float
    true_peak_db: float
    lowered: int  # stretches given less gain to stay under -1 dBTP
    rendered: int  # tracks rendered now
    cached: int  # tracks taken from the cache
    preview: bool
    elapsed_ms: int


class RenderSetFormats(RpcModel):
    formats: list[RenderSetFormat]  # MP3 only when the bundled FFmpeg can write it


class RenderPreviewResult(RpcModel):
    # A cache hit answers at once (``result``); otherwise a job renders it (``jobId``) and
    # ``job.finished`` carries the RenderResult.
    job_id: str | None = None
    result: RenderResult | None = None


# ---- stem export (SPEC 2.16) ----


class StemExportItem(RpcModel):
    track_id: int
    source: RenderSource = "mix"
    semitones: float = Field(default=0.0, ge=-12, le=12)
    target_bpm: float | None = Field(default=None, gt=0)


class StemExportParams(RpcModel):
    items: list[StemExportItem] = Field(min_length=1)
    format: StemExportFormat | None = None  # default: the stem_export_format setting
    template: str | None = Field(default=None, min_length=1, max_length=200)
    destination: str | None = None  # absolute folder; default: the daw_folder setting
    # Name of each source in file names (the UI language); English by default.
    stem_labels: dict[RenderSource, str] = Field(default_factory=dict)
    model: StemModel | None = None  # default: the stem_model setting

    @field_validator("destination")
    @classmethod
    def _check_destination(cls, value: str | None) -> str | None:
        return None if value is None else _optional_folder(value) or None


class StemExportNames(RpcModel):
    folder: str
    names: list[str]


class StemExportFile(RpcModel):
    track_id: int
    source: RenderSource
    path: str


class StemExportFailure(RpcModel):
    track_id: int
    source: RenderSource
    error: str
    error_info: ErrorInfo | None = None


class StemExportResult(RpcModel):
    folder: str
    files: list[StemExportFile]
    failed: list[StemExportFailure]


# ---- ideas: mashups and DJ mix (SPEC 2.15) ----

SuggestMode = Literal["mashup", "mix"]
EnergyDirection = Literal["keep", "up", "down"]
KeyRelation = Literal[
    "same", "adjacent", "relative", "diagonal", "energy_boost", "semitone_up", "none"
]


class SuggestFilters(RpcModel):
    """The "idea filter": limits the candidates in big libraries."""

    energy_min: int | None = Field(default=None, ge=1, le=10)
    energy_max: int | None = Field(default=None, ge=1, le=10)
    bpm_min: float | None = Field(default=None, gt=0)
    bpm_max: float | None = Field(default=None, gt=0)
    playlist_ids: list[int] = Field(default_factory=list)  # in any of them (smart ones too)
    genres: list[str] = Field(default_factory=list)


class SuggestParams(RpcModel):
    track_id: int  # deck A
    shift_a: int = Field(default=0, ge=-6, le=6)  # semitones applied to deck A
    allow_shift: bool = True  # try shifting B by up to ±max_shift semitones
    max_shift: int = Field(default=2, ge=0, le=6)
    filters: SuggestFilters = Field(default_factory=SuggestFilters)
    energy_direction: EnergyDirection = "up"  # DJ Mix: keep, raise or lower the energy
    exclude: list[int] = Field(default_factory=list)  # tracks never suggested
    # Leave out the tracks played in the last N days (SPEC 13.4); 0 = off.
    avoid_played_days: int = Field(default=0, ge=0, le=3650)
    limit: int = Field(default=50, ge=1, le=500)


class SuggestScores(RpcModel):
    key: float
    bpm: float
    energy: float
    vocal: float  # mashup only (0 in DJ Mix)
    genre: float
    phrase: float = 0.0  # DJ Mix only: how well the phrases fit (SPEC 14.1)


class SuggestReason(RpcModel):
    """One chip of the "why": the frontend writes the text in the UI language."""

    kind: Literal["key", "shift", "bpm", "vocals", "energy", "genre", "acapella", "phrase"]
    # key: the KeyRelation · shift: "b" · bpm: "same", "half", "double" · vocals: "a" (voice
    # in A + instrumental in B) or "b" · energy: "same", "up", "down" · genre: "same", "related"
    # · acapella: "mix" (B is a vocal-only track: it ranks last in DJ Mix) · phrase (DJ Mix):
    # "good" (sections built for the transition) or "poor" (not built for it)
    code: str
    value: float | None = None  # semitones, BPM difference in % or energy difference


# ---- mix points by phrases (SPEC 14.1) ----


class MixPointsParams(RpcModel):
    track_a: int  # the track playing
    track_b: int  # the one coming in
    style: MixPointStyle | None = None  # None: the setting
    # The overlap wanted (the longest that fits, up to this); None: 32 bars.
    overlap_bars: Literal[8, 16, 32] | None = None


class MixPointReason(RpcModel):
    """Why the points are where they are; the frontend writes the text.

    outro_intro (a_bars over b_bars) · short_intro / short_outro (bars: the overlap left) ·
    no_intro (bars: B's first bars over A) · no_outro (A's last phrases are used) ·
    drop_swap (bars before B's drop) · no_drop (B has no drop: intro over outro) · cut."""

    code: Literal[
        "outro_intro", "short_intro", "short_outro", "no_intro", "no_outro", "drop_swap",
        "no_drop", "cut",
    ]  # fmt: skip
    bars: int | None = None
    a_bars: int | None = None
    b_bars: int | None = None


class MixPoints(RpcModel):
    style: MixPointStyle  # the style used (drop_swap falls back without a drop in B)
    a_start: float  # seconds in A where B comes in ("Mix out" of A)
    a_end: float  # seconds in A where A is gone (= a_start for a cut)
    b_start: float  # seconds in B where it starts ("Mix in" of B)
    overlap_bars: int  # bars of A both play together (0 for a cut)
    overlap_seconds: float
    fit: float  # 0-1: how well the phrases fit
    reasons: list[MixPointReason]


class Suggestion(RpcModel):
    track: TrackSummary
    score: int  # 0-100
    shift_b: int  # semitones to apply to B
    key_b: KeyRef  # B's key after the shift
    relation: KeyRelation  # from A (shifted) to B (shifted)
    bpm_factor: float  # 0.5, 1 or 2: B's tempo is compared (and matched) at this multiple
    scores: SuggestScores
    reasons: list[SuggestReason]


class SuggestResult(RpcModel):
    mode: SuggestMode
    track_id: int
    shift_a: int
    candidates: int  # tracks scored after the filters
    played_recently: int = 0  # left out because they were played in the last N days
    items: list[Suggestion]
    elapsed_ms: float
    # What a score is made of, so the UI can rescore a manual key change of B: the key score
    # counts `key_weight` times and each semitone of shift costs `shift_penalty`.
    key_weight: float
    shift_penalty: float


# ---- mashup favorites (SPEC 2.15) ----

DeckStem = Literal["mix", "vocals", "instrumental"]
FavoriteSort = Literal["date", "rating"]


class FavoriteCombination(RpcModel):
    """What a favorite keeps: tracks, mode, key changes, cues, stems and tempo multiple."""

    track_a: int
    track_b: int
    mode: SuggestMode
    shift_a: int = Field(default=0, ge=-6, le=6)
    shift_b: int = Field(default=0, ge=-6, le=6)
    cue_a: float | None = Field(default=None, ge=0)  # where each deck plays from
    cue_b: float | None = Field(default=None, ge=0)
    stem_a: DeckStem = "mix"
    stem_b: DeckStem = "mix"
    bpm_factor: float = 1.0  # B is matched to A's tempo at this multiple: 0.5, 1 or 2

    @field_validator("bpm_factor")
    @classmethod
    def _factor(cls, value: float) -> float:
        if value not in (0.5, 1.0, 2.0):
            raise ValueError("bpm_factor must be 0.5, 1 or 2")
        return value


class FavoriteSaveParams(FavoriteCombination):
    rating: int = Field(default=0, ge=0, le=5)
    notes: str | None = Field(default=None, max_length=2000)


class Favorite(FavoriteCombination):
    id: int
    rating: int
    notes: str | None
    created_at: str
    a: TrackSummary
    b: TrackSummary


class FavoriteListParams(RpcModel):
    sort: FavoriteSort = "date"  # newest first, or best rated first (then newest)


class FavoriteList(RpcModel):
    items: list[Favorite]


class FavoriteUpdateParams(RpcModel):
    """Only the fields sent change; ``notes: null`` clears them."""

    favorite_id: int
    rating: int | None = Field(default=None, ge=0, le=5)
    notes: str | None = Field(default=None, max_length=2000)


class FavoriteIdParams(RpcModel):
    favorite_id: int


class FavoriteDeleteResult(RpcModel):
    deleted: bool


# ---- set builder (SPEC 2.17) ----

CurvePreset = Literal["warmup_peak_cooldown", "flat", "ascending", "custom"]
TransitionQuality = Literal["good", "fair", "bad"]


class CurvePoint(RpcModel):
    x: float = Field(ge=0, le=1)  # position in the set: 0 = first track, 1 = last
    energy: float = Field(ge=1, le=10)


class EnergyCurve(RpcModel):
    """Target energy along the set: a template or points drawn by hand (``custom``)."""

    preset: CurvePreset = "warmup_peak_cooldown"
    points: list[CurvePoint] = Field(default_factory=list, max_length=64)  # custom only

    @model_validator(mode="after")
    def _custom_points(self) -> "EnergyCurve":
        if self.preset == "custom" and len(self.points) < 2:
            raise ValueError("a custom curve needs at least 2 points")
        return self


class BuilderPool(RpcModel):
    """The tracks to build from: a playlist (smart ones too), a selection or the library."""

    playlist_id: int | None = None
    track_ids: list[int] = Field(default_factory=list)
    library: bool = False  # every track of the library


class BuilderGenerateParams(RpcModel):
    pool: BuilderPool
    curve: EnergyCurve = Field(default_factory=EnergyCurve)
    count: int | None = Field(default=None, ge=2, le=200)  # number of tracks…
    duration_min: float | None = Field(default=None, gt=0, le=1440)  # …or target minutes
    start_track_id: int | None = None
    allow_shift: bool = False  # transitions may shift the next track ±2 semitones
    seed: int = 0  # breaks ties: the same input and seed give the same set
    beam_width: int = Field(default=50, ge=1, le=500)
    # Leave out the pool tracks played in the last N days (SPEC 13.4); 0 = off. The first
    # track, if chosen, stays.
    avoid_played_days: int = Field(default=0, ge=0, le=3650)


class BuilderScoreParams(RpcModel):
    """Score an order as it is (after reordering or replacing by hand)."""

    track_ids: list[int] = Field(min_length=1)
    curve: EnergyCurve = Field(default_factory=EnergyCurve)
    allow_shift: bool = False


class BuilderAlternativesParams(BuilderScoreParams):
    position: int = Field(ge=0)  # the track to replace
    pool: BuilderPool = Field(default_factory=BuilderPool)  # where to look (empty = library)
    limit: int = Field(default=10, ge=1, le=100)
    avoid_played_days: int = Field(default=0, ge=0, le=3650)


class BuilderTransition(RpcModel):
    """From the previous track into this one (DJ Mix scoring, SPEC 2.15)."""

    score: float  # 0-1, the DJ Mix weighted score
    quality: TransitionQuality  # good (green) / fair (amber) / bad (red)
    clash: bool  # the keys do not mix (key score 0): only when there was no alternative
    # On a clash in a generated set: pool tracks left out that mix with both neighbours
    # (0 = the clash was unavoidable with this pool). None otherwise, and when scoring an
    # order by hand (the pool is then just the set).
    mixable_outside: int | None = None
    relation: KeyRelation
    shift: int  # semitones applied to this track (allow_shift)
    bpm_factor: float
    bpm_delta: float  # % between the tempos (at the factor)
    energy_delta: int | None
    scores: SuggestScores


class BuilderItem(RpcModel):
    track: TrackSummary
    target_energy: float
    transition: BuilderTransition | None  # None for the first track


class BuilderResult(RpcModel):
    items: list[BuilderItem]
    mean_score: float  # mean transition score
    clashes: int  # transitions whose keys do not mix
    duration: float  # seconds
    pool_size: int  # analysed tracks the set was built from
    skipped: int  # pool tracks without key or BPM
    played_recently: int = 0  # pool tracks left out: played in the last N days
    elapsed_ms: float


class BuilderAlternative(RpcModel):
    track: TrackSummary
    delta: float  # change of the set's objective if this track replaces the one there
    into: BuilderTransition | None  # previous → this one (None at the start)
    out: BuilderTransition | None  # this one → next (None at the end)


class BuilderAlternatives(RpcModel):
    items: list[BuilderAlternative]


# Method name -> (params model or None, result model). Used by scripts/gen-types.
METHODS: dict[str, tuple[type[RpcModel] | None, type[RpcModel]]] = {
    "engine.ping": (None, PingResult),
    "engine.version": (None, VersionResult),
    "job.cancel": (JobCancelParams, JobCancelResult),
    "library.addPaths": (AddPathsParams, JobStarted),
    "library.list": (LibraryQuery, LibraryPage),
    "library.get": (TrackIdParams, TrackDetail),
    "library.ids": (LibraryQuery, TrackIdList),
    "library.remove": (TrackIdsParams, RemoveResult),
    "library.genres": (None, GenreList),
    "library.stats": (None, LibraryStats),
    "analysis.start": (AnalysisStartParams, AnalysisStarted),
    "analysis.reanalyze": (TrackIdsParams, AnalysisStarted),
    "track.update": (TrackUpdateParams, TrackDetail),
    "quality.review": (QualityReviewParams, QualityReviewResult),
    "quality.spectrogram": (SpectrogramParams, SpectrogramResult),
    "mix.points": (MixPointsParams, MixPoints),
    "render.set": (RenderSetParams, JobStarted),  # result: RenderSetResult
    "render.setFormats": (None, RenderSetFormats),
    "energy.status": (None, EnergyStatus),
    "energy.ratingQueue": (EnergyRatingQueueParams, EnergyRatingQueue),
    "energy.rate": (EnergyRateParams, EnergyStatus),
    "energy.calibrate": (EnergyCalibrateParams, EnergyCalibrateResult),
    "energy.revert": (None, EnergyRevertResult),
    "energy.importPreview": (EnergyImportPreviewParams, EnergyImportPreview),
    "energy.import": (EnergyImportParams, EnergyImportResult),
    "keyPersonal.readTags": (None, KeyTagsReadResult),
    "keyPersonal.status": (None, KeyPersonalStatus),
    "keyPersonal.compare": (None, KeyComparison),
    "keyPersonal.calibrate": (KeyCalibrateParams, KeyCalibrateResult),
    "keyPersonal.revert": (None, KeyRevertResult),
    "cues.list": (TrackIdParams, CueList),
    "cues.set": (CueSetParams, Cue),
    "cues.delete": (CueSlotParams, CueDeleteResult),
    "cues.resetAuto": (TrackIdParams, CueList),
    "cueReview.queue": (CueReviewQueueParams, CueReviewQueue),
    "cueReview.set": (CueReviewSetParams, CueReviewSetResult),
    "cueReview.delete": (CueReviewDeleteParams, CueReviewReport),
    "cueReview.report": (None, CueReviewReport),
    "grid.update": (GridUpdateParams, GridResult),
    "grid.reset": (TrackIdParams, GridResult),
    "grid.lock": (GridLockParams, GridResult),
    "grid.snapCues": (GridSnapCuesParams, GridResult),
    "tags.preview": (TagPreviewParams, TagPreview),
    "tags.write": (TagWriteParams, JobStarted),
    "tags.undo": (TagUndoParams, JobStarted),
    "tags.history": (TagHistoryParams, TagHistory),
    "tags.cleanPreview": (CleanParams, TagPreview),
    "tags.clean": (CleanParams, JobStarted),
    "tags.editPreview": (EditParams, TagPreview),
    "tags.edit": (EditParams, JobStarted),
    "settings.get": (None, Settings),
    "settings.set": (SettingsUpdate, Settings),
    "playlists.tree": (None, PlaylistTree),
    "playlists.create": (PlaylistCreateParams, PlaylistNode),
    "playlists.update": (PlaylistUpdateParams, PlaylistNode),
    "playlists.move": (PlaylistMoveParams, PlaylistTree),
    "playlists.delete": (PlaylistIdParams, PlaylistDeleteResult),
    "playlists.addTracks": (PlaylistTracksParams, PlaylistTracksResult),
    "playlists.removeTracks": (PlaylistTracksParams, PlaylistTracksResult),
    "playlists.reorderTracks": (PlaylistTracksParams, PlaylistTracksResult),
    "playlists.importM3u": (M3UImportParams, M3UImportResult),
    "playlists.exportM3u": (M3UExportParams, M3UExportResult),
    "export.rekordbox": (ExportOptions, JobStarted),
    "export.traktor": (ExportOptions, JobStarted),
    "export.traktorStatus": (None, CollectionStatus),
    "export.serato": (ExportOptions, JobStarted),
    "export.virtualdj": (ExportOptions, JobStarted),
    "export.virtualdjStatus": (None, CollectionStatus),
    "export.engineDj": (ExportOptions, JobStarted),
    "export.engineDjStatus": (None, CollectionStatus),
    "import.detect": (None, ImportSources),
    "import.preview": (ImportOptions, JobStarted),  # result: ImportReport
    "import.apply": (ImportOptions, JobStarted),  # result: ImportReport
    "import.undo": (ImportUndoParams, ImportUndoResult),
    "import.history": (None, ImportHistory),
    "history.detect": (None, HistorySources),
    "history.import": (HistoryImportParams, JobStarted),  # result: HistoryImportResult
    "history.list": (HistoryQuery, HistoryList),
    "history.markPlayed": (HistoryMarkParams, HistoryMarkResult),
    "history.deleteSession": (HistorySessionParams, HistoryDeleteResult),
    "duplicates.scan": (DuplicateScanOptions, JobStarted),  # result: DuplicateScanResult
    "duplicates.list": (None, DuplicateList),
    "duplicates.resolve": (DuplicateResolveParams, DuplicateResolveResult),
    "duplicates.undo": (DuplicateUndoParams, DuplicateUndoResult),
    "convert.plan": (ConvertOptions, JobStarted),  # result: ConvertReport (nothing written)
    "convert.apply": (ConvertOptions, JobStarted),  # result: ConvertReport
    "stems.status": (None, StemsStatus),
    "stems.downloadModel": (StemModelParams, JobStarted),
    "stems.downloadGpu": (None, JobStarted),  # result: GpuRuntimeStatus
    "stems.removeGpu": (None, StemsStatus),
    "stems.separate": (StemsSeparateParams, JobStarted),
    "stems.get": (StemsGetParams, StemsGetResult),
    "stems.clearCache": (None, StemsCacheInfo),
    "render.preview": (RenderSpec, RenderPreviewResult),
    "stems.exportPreview": (StemExportParams, StemExportNames),
    "stems.export": (StemExportParams, JobStarted),
    "suggest.mashups": (SuggestParams, SuggestResult),
    "suggest.mixouts": (SuggestParams, SuggestResult),
    "favorites.list": (FavoriteListParams, FavoriteList),
    "favorites.save": (FavoriteSaveParams, Favorite),
    "favorites.update": (FavoriteUpdateParams, Favorite),
    "favorites.delete": (FavoriteIdParams, FavoriteDeleteResult),
    "builder.generate": (BuilderGenerateParams, BuilderResult),
    "builder.score": (BuilderScoreParams, BuilderResult),
    "builder.alternatives": (BuilderAlternativesParams, BuilderAlternatives),
}

# Notification name -> params model.
NOTIFICATIONS: dict[str, type[RpcModel]] = {
    "progress": ProgressParams,
    "event": EventParams,
}

# Event type -> payload model (carried inside ``event`` notifications).
EVENTS: dict[str, type[RpcModel]] = {
    "job.finished": JobFinished,
    "job.started": JobStartedEvent,
    "analysis.trackDone": AnalysisTrackDone,
}

# Models that only travel nested inside generic payloads (e.g. ``JobFinished.result``)
# but that the frontend still needs typed.
EXTRA_MODELS: list[type[RpcModel]] = [
    HistoryImportResult,
    RenderSetResult,
    DuplicateScanResult,
    ConvertReport,
    RpcErrorData,
    AddPathsResult,
    AnalysisSummary,
    TagWriteResult,
    TagUndoResult,
    ExportResult,
    ImportReport,
    StemModelDownloaded,
    StemsSeparateResult,
    RenderResult,
    StemExportResult,
]
