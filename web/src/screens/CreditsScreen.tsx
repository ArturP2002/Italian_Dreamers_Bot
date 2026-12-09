import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { homeAssets } from "../assets/backgrounds";
import { type Language, t, tf } from "../i18n/messages";
import {
  buyUnlimited,
  cancelUnlimited,
  fetchConfig,
  fetchMe,
  type MeUser,
  type PublicConfig,
} from "../lib/api";
import { openStarsInvoice } from "../lib/telegramPay";

type Props = {
  language: Language;
  me?: MeUser | null;
  onCreditsChange?: () => void;
};

type View = "main" | "manage";

function formatDate(iso: string | null | undefined, language: Language): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleDateString(language === "it" ? "it-IT" : "ru-RU", {
      day: "numeric",
      month: "long",
    });
  } catch {
    return "—";
  }
}

export function CreditsScreen({ language, me: meProp = null, onCreditsChange }: Props) {
  const [me, setMe] = useState<MeUser | null>(meProp);
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View>("main");
  const [cancelOpen, setCancelOpen] = useState(false);

  const reload = async () => {
    const user = await fetchMe();
    setMe(user);
  };

  useEffect(() => {
    if (meProp) setMe(meProp);
  }, [meProp]);

  useEffect(() => {
    void reload();
    void fetchConfig().then(setConfig);
  }, []);

  const eur = config?.prices.unlimited_sub_eur ?? 15;
  const ready = me != null;
  const hasPlus = Boolean(me?.has_unlimited);
  const canceled = Boolean(me?.subscription_canceled);
  const plusUntil = formatDate(me?.unlimited_until, language);
  const lockedLetters = me?.unread_locked_count ?? 0;
  const lockedLikes = me?.likes_locked_count ?? 0;
  const gifts = me?.gift_credits_left ?? 0;
  const grace = me?.catalog_grace_days_left;
  const female = me?.gender === "female";

  const state: "loading" | "active" | "expired" | "none" = !ready
    ? "loading"
    : hasPlus
      ? "active"
      : me?.unlimited_until
        ? "expired"
        : "none";

  const onBuy = async () => {
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      // Payment rail: Stars under the hood until card/EUR scheme is ready — CTA shows 15 € only.
      const res = await buyUnlimited();
      if (res.already) {
        setInfo(tf(language, "subActiveDot", { date: plusUntil }));
        onCreditsChange?.();
        await reload();
        return;
      }
      if (!res.invoice_url) {
        setError(t(language, "errorGeneric"));
        return;
      }
      const status = await openStarsInvoice(res.invoice_url);
      if (status === "paid") {
        setInfo(t(language, "paymentPaid"));
        onCreditsChange?.();
        await reload();
      } else if (status === "cancelled") {
        setInfo(t(language, "paymentCancelled"));
      } else if (status === "pending") {
        setInfo(t(language, "invoiceSent"));
      } else {
        setError(t(language, "errorGeneric"));
      }
    } catch {
      setError(t(language, "errorGeneric"));
    } finally {
      setBusy(false);
    }
  };

  const onCancel = async () => {
    setBusy(true);
    setError(null);
    try {
      await cancelUnlimited();
      setCancelOpen(false);
      setView("main");
      setInfo(t(language, "subCancelOk"));
      onCreditsChange?.();
      await reload();
    } catch {
      setError(t(language, "errorGeneric"));
    } finally {
      setBusy(false);
    }
  };

  const benefits = (
    <ul className="balance-rules balance-rules--icons">
      <li>
        <span className="balance-rule__icon" aria-hidden>✉</span>
        <span>
          <strong>{t(language, "subRuleChatsTitle")}</strong> — {t(language, "subRuleChatsBody")}
        </span>
      </li>
      <li>
        <span className="balance-rule__icon" aria-hidden>♡</span>
        <span>
          <strong>{t(language, "subRuleHeartsTitle")}</strong> — {t(language, "subRuleHeartsBody")}
        </span>
      </li>
      <li>
        <span className="balance-rule__icon" aria-hidden>✦</span>
        <span>
          <strong>{t(language, "subRuleCatalogTitle")}</strong> — {t(language, "subRuleCatalogBody")}
        </span>
      </li>
      <li>
        <span className="balance-rule__icon" aria-hidden>↻</span>
        <span>
          <strong>{t(language, "subRuleRenewTitle")}</strong> — {t(language, "subRuleRenewBody")}
        </span>
      </li>
    </ul>
  );

  const activeStatusLine =
    state === "active" ? (
      <p className={`sub-active-status${canceled ? " is-canceled" : ""}`}>
        {canceled ? (
          tf(language, "subActiveCanceled", { date: plusUntil })
        ) : (
          <>
            <span className="sub-active-dot" aria-hidden />
            <span>{tf(language, "subActiveDot", { date: plusUntil }).replace(/^●\s*/, "")}</span>
          </>
        )}
      </p>
    ) : null;

  if (view === "manage" && hasPlus) {
    return (
      <section className="screen screen--milky balance-screen">
        <button type="button" className="work-back work-back--btn" onClick={() => setView("main")}>
          ← {t(language, "back")}
        </button>
        <h1 className="work-title">{t(language, "subManageTitle")}</h1>
        {activeStatusLine}
        <dl className="sub-manage-list sub-manage-card">
          <div>
            <dt>{t(language, "subManageTariff")}</dt>
            <dd>{tf(language, "subManageTariffValue", { eur })}</dd>
          </div>
          <div>
            <dt>{t(language, "subManageNext")}</dt>
            <dd>{canceled ? "—" : plusUntil}</dd>
          </div>
          <div>
            <dt>{t(language, "subManagePay")}</dt>
            <dd>
              Telegram Stars
              <span className="sub-manage-muted"> · {t(language, "subManagePayChange")}</span>
            </dd>
          </div>
          <div>
            <dt>{t(language, "subManageHistory")}</dt>
            <dd>—</dd>
          </div>
        </dl>
        <p className="home-meta sub-manage-note">{tf(language, "subManageNote", { date: plusUntil })}</p>
        {!canceled ? (
          <button type="button" className="sub-manage-cancel" onClick={() => setCancelOpen(true)}>
            {t(language, "subCancel")}
          </button>
        ) : null}
        {error ? <p className="form-error">{error}</p> : null}

        {cancelOpen ? (
          <div className="balance-sheet" role="dialog" aria-modal="true" onClick={() => setCancelOpen(false)}>
            <div className="balance-sheet__panel" onClick={(e) => e.stopPropagation()}>
              <h2 className="balance-sheet__title">{t(language, "subCancelConfirmTitle")}</h2>
              <p className="work-body">{tf(language, "subCancelConfirmBody", { date: plusUntil })}</p>
              <button
                type="button"
                className="btn btn--block btn--champagne"
                disabled={busy}
                onClick={() => setCancelOpen(false)}
              >
                {t(language, "subCancelKeep")}
              </button>
              <button type="button" className="sub-manage-cancel" disabled={busy} onClick={() => void onCancel()}>
                {t(language, "subCancel")}
              </button>
            </div>
          </div>
        ) : null}
      </section>
    );
  }

  return (
    <section className="screen screen--milky balance-screen">
      <Link to="/" className="work-back work-back--sticky">
        ← {t(language, "backHome")}
      </Link>

      <article className="balance-hero">
        <img className="balance-hero__bg" src={homeAssets.credits} alt="" />
        <div className="balance-hero__veil" />
        <div className="balance-hero__body">
          <p className="balance-hero__eyebrow">{t(language, "subEyebrow")}</p>
          {state === "loading" ? (
            <>
              <h1 className="balance-hero__title">Dreamers Plus</h1>
              <p className="balance-hero__sub">…</p>
            </>
          ) : state === "active" ? (
            <>
              <h1 className="balance-hero__title">Dreamers Plus</h1>
              <p className="balance-hero__sub">{t(language, "subNoneHint")}</p>
            </>
          ) : state === "expired" ? (
            <>
              <h1 className="balance-hero__title">{tf(language, "subExpiredTitle", { date: plusUntil })}</h1>
              <p className="balance-hero__sub">{t(language, "subExpiredHint")}</p>
            </>
          ) : (
            <>
              <h1 className="balance-hero__title">{t(language, "subNoneTitle")}</h1>
              <p className="balance-hero__sub">{t(language, "subNoneHint")}</p>
            </>
          )}
        </div>
      </article>

      {activeStatusLine}

      {state === "expired" ? (
        <article className="sub-wait-card">
          <h2>{t(language, "subExpiredWaitTitle")}</h2>
          <p>
            {tf(language, "subExpiredWaitBody", {
              letters: lockedLetters,
              likes: lockedLikes,
            })}
          </p>
          <div className="sub-wait-card__blur" aria-hidden>
            <span />
            <span />
            <span />
          </div>
          <button type="button" className="btn btn--block btn--champagne" disabled={busy} onClick={() => void onBuy()}>
            {tf(language, "subReturnCta", { eur })}
          </button>
          {grace != null ? (
            <p className="home-meta">{tf(language, "subExpiredGrace", { n: grace })}</p>
          ) : null}
        </article>
      ) : (
        <>
          {state !== "loading" ? benefits : null}

          {state === "none" ? (
            <button type="button" className="btn btn--block btn--champagne" disabled={busy} onClick={() => void onBuy()}>
              {tf(language, "subConnectCta", { eur })}
            </button>
          ) : null}

          {state === "none" && gifts > 0 ? (
            <p className="balance-footnote">
              {tf(language, female ? "subGiftFootF" : "subGiftFootM", { n: gifts })}
            </p>
          ) : null}

          {state === "active" ? (
            <button
              type="button"
              className="btn btn--block sub-connected-btn"
              onClick={() => setView("manage")}
            >
              {!canceled ? t(language, "subManage") : t(language, "subConnected")}
            </button>
          ) : null}
        </>
      )}

      {info ? <p className="home-meta">{info}</p> : null}
      {error ? <p className="form-error">{error}</p> : null}
    </section>
  );
}
