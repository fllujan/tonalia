// "Tonalidad personal" (Settings → Analysis, next to Energía personal): how often the
// analysed key agrees with the key the files' own tags carry, and a calibration of the key
// decision to those tags, measured on tracks it was not fitted on before it is applied.
// Everything runs on this computer; keys edited by hand or imported never change.
import { KeyRound } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatCount } from "../../lib/format";
import { errorMessage } from "../../lib/errors";
import type { KeyAgreement, KeyCalibrateResult } from "../../lib/rpc.types";
import { useCalibrateKey, useKeyComparison, useReadKeyTags, useRevertKey } from "./api";

const CONFUSIONS = ["fifth", "relative", "parallel", "other"] as const;

export function KeyPersonalCard() {
  const { t, i18n } = useTranslation();
  const comparison = useKeyComparison();
  const read = useReadKeyTags();
  const calibrate = useCalibrateKey();
  const revert = useRevertKey();
  const [preview, setPreview] = useState<KeyCalibrateResult | null>(null);

  const lang = i18n.language;
  const pct = (v: number) =>
    new Intl.NumberFormat(lang, { style: "percent", maximumFractionDigits: 0 }).format(v);
  const dec = (v: number) =>
    new Intl.NumberFormat(lang, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(v);
  const count = (n: number) => formatCount(n, lang);

  const data = comparison.data;
  const status = data?.status;
  const agreement = data?.agreement;
  const busy = read.isPending || calibrate.isPending || revert.isPending;
  const enough = status != null && status.references >= status.needed;
  const failure = read.error ?? calibrate.error ?? revert.error;

  const runCalibration = (apply: boolean) =>
    calibrate.mutate(apply, { onSuccess: (r) => setPreview(apply ? null : r) });

  return (
    <div className="flex flex-col gap-3 rounded-md border border-border bg-surface-2 p-5 shadow-card">
      <h2 className="flex items-center gap-2 text-section">
        <KeyRound size={16} strokeWidth={1.5} aria-hidden className="text-primary-ink" />
        {t("keyPersonal.title")}
      </h2>
      <p className="text-[12px] text-text-2">{t("keyPersonal.text")}</p>

      {status?.model === "personal" && status.calibration && (
        <p className="text-[12px] text-text-2">
          {t("keyPersonal.personal", {
            before: pct(status.calibration.before.exact),
            after: pct(status.calibration.after.exact),
            count: status.calibration.tracks,
            n: count(status.calibration.tracks),
          })}
        </p>
      )}

      {agreement && agreement.tracks > 0 ? (
        <Agreement
          agreement={agreement}
          inCandidates={data.inCandidates}
          pct={pct}
          dec={dec}
          count={count}
        />
      ) : (
        data && <p className="text-[12px] text-text-3">{t("keyPersonal.none")}</p>
      )}
      {data != null && data.needsReanalysis > 0 && (
        <p className="text-[12px] text-text-3">
          {t("keyPersonal.needsReanalysis", {
            count: data.needsReanalysis,
            n: count(data.needsReanalysis),
          })}
        </p>
      )}
      {data != null && data.protected > 0 && (
        <p className="text-[12px] text-text-3">
          {t("keyPersonal.protected", { count: data.protected, n: count(data.protected) })}
        </p>
      )}
      {read.data && (
        <p role="status" className="text-[12px] text-text-2">
          {t("keyPersonal.readDone", {
            count: read.data.scanned,
            found: count(read.data.found),
            scanned: count(read.data.scanned),
          })}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => read.mutate()}
          className="h-8 rounded-sm border border-border bg-surface-3 px-3 text-control hover:border-border-strong disabled:opacity-50"
        >
          {read.isPending ? t("keyPersonal.reading") : t("keyPersonal.readTags")}
        </button>
        <button
          type="button"
          disabled={busy || !enough}
          onClick={() => runCalibration(false)}
          className={
            preview
              ? "h-8 rounded-sm border border-border bg-surface-3 px-3 text-control hover:border-border-strong disabled:opacity-50"
              : "h-8 rounded-sm bg-primary px-3 text-control font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
          }
        >
          {calibrate.isPending && !preview
            ? t("keyPersonal.calibrating")
            : t("keyPersonal.calibrate")}
        </button>
        {status && !enough && (
          <span className="text-[12px] text-text-3">
            {t("keyPersonal.needMore", {
              needed: count(status.needed),
              count: count(status.references),
            })}
          </span>
        )}
        {status?.model === "personal" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => revert.mutate(undefined, { onSuccess: () => setPreview(null) })}
            className="ml-auto h-8 rounded-sm px-2 text-control text-text-2 hover:bg-surface-3 hover:text-text disabled:opacity-50"
          >
            {t("keyPersonal.revert")}
          </button>
        )}
      </div>

      {preview && (
        <div className="flex flex-col gap-2 rounded-md border border-border bg-surface-1 p-4">
          <div className="text-label uppercase text-text-3">{t("keyPersonal.result.title")}</div>
          <p className="flex items-baseline gap-2">
            <span className="text-control text-text-2">{t("keyPersonal.exact")}</span>
            <span className="font-mono text-data-lg tabular text-text-3">
              {pct(preview.before.exact)}
            </span>
            <span aria-hidden className="text-text-3">
              →
            </span>
            <span className="font-mono text-data-lg tabular text-text">
              {pct(preview.after.exact)}
            </span>
          </p>
          <p className="text-[12px] text-text-2">
            {t("keyPersonal.result.mirex", {
              before: dec(preview.before.mirex),
              after: dec(preview.after.mirex),
            })}
          </p>
          <p className="text-[12px] text-text-3">
            {t("keyPersonal.result.note", { count: preview.tracks, n: count(preview.tracks) })}
          </p>
          {preview.improves ? (
            <div>
              <button
                type="button"
                disabled={busy}
                onClick={() => runCalibration(true)}
                className="h-8 rounded-sm bg-primary px-3 text-control font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
              >
                {t("keyPersonal.apply")}
              </button>
              <p className="mt-1.5 text-[12px] text-text-3">{t("keyPersonal.untouched")}</p>
            </div>
          ) : (
            <p className="rounded-sm border border-warning/40 bg-warning/10 px-3 py-2 text-[12px] text-text">
              {t("keyPersonal.noGain")}
            </p>
          )}
        </div>
      )}
      {calibrate.data?.applied && !preview && (
        <p role="status" className="text-[12px] text-success">
          {t("keyPersonal.applied", {
            count: calibrate.data.updated,
            n: count(calibrate.data.updated),
          })}
        </p>
      )}
      {failure && (
        <p role="alert" className="text-[12px] text-danger">
          {errorMessage(failure)}
        </p>
      )}
    </div>
  );
}

function Agreement({
  agreement,
  inCandidates,
  pct,
  dec,
  count,
}: {
  agreement: KeyAgreement;
  inCandidates: number;
  pct: (v: number) => string;
  dec: (v: number) => string;
  count: (n: number) => string;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-8">
        <div className="flex flex-col">
          <span className="text-label uppercase text-text-3">{t("keyPersonal.exact")}</span>
          <span className="font-mono text-data-lg tabular">{pct(agreement.exact)}</span>
        </div>
        <div className="flex flex-col" title={t("keyPersonal.mirexHelp")}>
          <span className="text-label uppercase text-text-3">{t("keyPersonal.mirex")}</span>
          <span className="font-mono text-data-lg tabular">{dec(agreement.mirex)}</span>
        </div>
      </div>
      <p className="text-[12px] text-text-2">
        {t("keyPersonal.compared", { count: agreement.tracks, n: count(agreement.tracks) })}
        {" · "}
        {t("keyPersonal.inCandidates", { percent: pct(inCandidates / agreement.tracks) })}
      </p>
      <dl className="flex flex-wrap gap-x-4 gap-y-1 text-[12px]">
        {CONFUSIONS.map((c) => (
          <div key={c} className="flex items-baseline gap-1.5">
            <dt className="text-text-3">{t(`keyPersonal.confusions.${c}`)}</dt>
            <dd className="font-mono tabular text-text">{count(agreement.confusions[c] ?? 0)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
