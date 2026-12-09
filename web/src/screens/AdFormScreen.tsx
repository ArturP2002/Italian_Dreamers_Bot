import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { type Language, t, tf } from "../i18n/messages";
import {
  fetchConfig,
  fetchMyAds,
  submitAd,
  type AdRequestItem,
  type PublicConfig,
} from "../lib/api";

type Props = { language: Language };
type Tab = "ad" | "collab";

const AD_CATEGORIES = [
  { id: "restaurants", key: "adsCatRestaurants" as const },
  { id: "mens_goods", key: "adsCatMens" as const },
  { id: "language_courses", key: "adsCatLang" as const },
  { id: "other", key: "adsCatOther" as const },
];

const COLLAB_CATEGORIES = [
  { id: "travel", key: "adsCatTravel" as const },
  { id: "restaurants", key: "adsCatRestaurants" as const },
  { id: "language_courses", key: "adsCatLang" as const },
  { id: "photo", key: "adsCatPhoto" as const },
  { id: "weddings", key: "adsCatWeddings" as const },
  { id: "blogger", key: "adsCatBlogger" as const },
  { id: "other", key: "adsCatOther" as const },
];

function statusLabel(language: Language, status: string): string {
  const map: Record<string, Parameters<typeof t>[1]> = {
    pending: "adsStatusPending",
    awaiting_payment: "adsStatusAwaiting",
    queued: "adsStatusQueued",
    active: "adsStatusActive",
    expired: "adsStatusExpired",
    rejected: "adsStatusRejected",
  };
  const key = map[status];
  return key ? t(language, key) : status;
}

function formatMembers(n: number, language: Language): string {
  try {
    return n.toLocaleString(language === "it" ? "it-IT" : "ru-RU");
  } catch {
    return String(n);
  }
}

export function AdFormScreen({ language }: Props) {
  const [tab, setTab] = useState<Tab>("ad");
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [mine, setMine] = useState<AdRequestItem[]>([]);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("other");
  const [body, setBody] = useState("");
  const [contact, setContact] = useState("");
  const [desiredDate, setDesiredDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState<AdRequestItem | null>(null);
  const myRequestsRef = useRef<HTMLDivElement>(null);

  const reload = async () => {
    setMine(await fetchMyAds());
  };

  useEffect(() => {
    void fetchConfig().then(setConfig);
    void reload();
  }, []);

  useEffect(() => {
    setCategory(tab === "collab" ? "travel" : "other");
  }, [tab]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      const created = await submitAd({
        title: tab === "collab" ? `[collab] ${title}` : title,
        category,
        body,
        contact: contact || undefined,
        desired_date: tab === "ad" ? desiredDate || undefined : undefined,
      });
      setSubmitted(created);
      window.scrollTo({ top: 0 });
      setTitle("");
      setBody("");
      setContact("");
      setDesiredDate("");
      await reload();
    } catch {
      setError(t(language, "errorGeneric"));
    } finally {
      setBusy(false);
    }
  };

  const showMyRequests = () => {
    setSubmitted(null);
    requestAnimationFrame(() => myRequestsRef.current?.scrollIntoView({ block: "start" }));
  };

  const members = config?.channel_members;
  const cats = tab === "ad" ? AD_CATEGORIES : COLLAB_CATEGORIES;

  if (submitted) {
    return (
      <section className="screen screen--milky">
        <Link to="/" className="work-back work-back--sticky">
          ← {t(language, "backHome")}
        </Link>
        <div className="ads-done">
          <div className="ads-done__icon" aria-hidden>
            ✓
          </div>
          <h1 className="work-title">{t(language, "adsDoneTitle")}</h1>
          <p className="work-body">{tf(language, "adsDoneBody", { title: submitted.title })}</p>
          <button type="button" className="btn btn--block btn--dark" onClick={showMyRequests}>
            {t(language, "adsDoneMyRequests")}
          </button>
          <button type="button" className="btn btn--block ads-done__secondary" onClick={() => setSubmitted(null)}>
            {t(language, "adsDoneNew")}
          </button>
          <Link to="/" className="btn btn--block ads-done__secondary">
            {t(language, "toHome")}
          </Link>
        </div>
      </section>
    );
  }

  return (
    <section className="screen screen--milky ads-screen">
      <Link to="/" className="work-back work-back--sticky">
        ← {t(language, "backHome")}
      </Link>
      <h1 className="work-title">{t(language, "adsTitle")}</h1>
      <p className="ads-subtitle">
        {tf(language, "adsChannelLine", {
          n: members != null ? formatMembers(members, language) : "…",
        })}
      </p>

      <div className="ads-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          className={`ads-tabs__btn${tab === "ad" ? " is-active" : ""}`}
          aria-selected={tab === "ad"}
          onClick={() => setTab("ad")}
        >
          {t(language, "adsTabAd")}
        </button>
        <button
          type="button"
          role="tab"
          className={`ads-tabs__btn${tab === "collab" ? " is-active" : ""}`}
          aria-selected={tab === "collab"}
          onClick={() => setTab("collab")}
        >
          {t(language, "adsTabCollab")}
        </button>
      </div>

      <p className={tab === "ad" ? "ads-intro-card" : "home-meta"}>
        {t(language, tab === "ad" ? "adsAdIntro" : "adsCollabIntro")}
      </p>

      <form className="wizard-form" onSubmit={(e) => void onSubmit(e)}>
        <div className="ads-chips" role="group" aria-label={t(language, "adsCategory")}>
          {cats.map((c) => (
            <button
              key={c.id}
              type="button"
              className={`ads-chip${category === c.id ? " is-active" : ""}`}
              onClick={() => setCategory(c.id)}
            >
              {t(language, c.key)}
            </button>
          ))}
        </div>

        <label className="field">
          <span>{t(language, "adsCompany")}</span>
          <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={120} />
        </label>
        <label className="field">
          <span>{t(language, tab === "collab" ? "adsIdeaLabel" : "adsOfferLabel")}</span>
          <textarea rows={5} value={body} onChange={(e) => setBody(e.target.value)} required />
        </label>
        <label className="field">
          <span>{t(language, tab === "collab" ? "adsSiteLabel" : "adsContact")}</span>
          <input value={contact} onChange={(e) => setContact(e.target.value)} maxLength={255} />
        </label>
        {tab === "ad" ? (
          <label className="field">
            <span>{t(language, "adsDesiredDate")}</span>
            <input value={desiredDate} onChange={(e) => setDesiredDate(e.target.value)} maxLength={64} />
          </label>
        ) : null}
        <button type="submit" className="btn btn--block btn--champagne" disabled={busy}>
          {t(language, tab === "collab" ? "adsCollabSubmit" : "adsSubmit")}
        </button>
      </form>

      {info ? <p className="home-meta">{info}</p> : null}
      {error ? <p className="form-error">{error}</p> : null}

      {mine.length > 0 ? (
        <div className="ads-mine" ref={myRequestsRef}>
          <h2 className="letter-card__label">{t(language, "adsMyRequests")}</h2>
          <ul className="admin-list">
            {mine.map((ad) => (
              <li key={ad.id} className="admin-payment">
                <strong>
                  #{ad.id} · {ad.title}
                </strong>
                <span>{statusLabel(language, ad.status)}</span>
                {ad.moderation_feedback ? <span>{ad.moderation_feedback}</span> : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
