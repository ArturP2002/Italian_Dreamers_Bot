import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { type Language, t } from "../i18n/messages";
import {
  fetchCatalogProfile,
  fileComplaint,
  mediaUrl,
  type CatalogProfile,
} from "../lib/api";

type HeaderProps = {
  language: Language;
  requestId: number;
  name: string;
  age?: number | null;
  city?: string | null;
  heightCm?: number | null;
  verified?: boolean;
  photoUrl?: string | null;
  profileId?: number | null;
  canReport?: boolean;
  onNotInterested?: () => void;
  onReportSent?: (msg: string) => void;
};

export function ChatThreadHeader({
  language,
  requestId,
  name,
  age,
  city,
  heightCm,
  verified,
  photoUrl,
  profileId,
  canReport = true,
  onNotInterested,
  onReportSent,
}: HeaderProps) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState("");
  const [reportBusy, setReportBusy] = useState(false);
  const [reportErr, setReportErr] = useState<string | null>(null);

  const title = age ? `${name}, ${age}` : name || t(language, "chatTitle");
  const subParts: string[] = [];
  if (city) subParts.push(city);
  if (heightCm && heightCm > 0) subParts.push(`${heightCm} ${t(language, "chatHeightUnit")}`);
  const subtitle = subParts.join(" · ");

  const submitReport = async () => {
    if (!reportReason.trim() || reportBusy) return;
    setReportBusy(true);
    setReportErr(null);
    try {
      await fileComplaint({ reason: reportReason.trim(), message_request_id: requestId });
      setReportOpen(false);
      setReportReason("");
      onReportSent?.(t(language, "reportSent"));
    } catch {
      setReportErr(t(language, "errorGeneric"));
    } finally {
      setReportBusy(false);
    }
  };

  const whoContent = (
    <>
      <div className="chat-header__photo">
        {photoUrl ? <img src={mediaUrl(photoUrl)} alt="" /> : <span>{(name || "?").slice(0, 1)}</span>}
      </div>
      <div className="chat-header__info">
        <div className="chat-header__name-row">
          <h1 className="chat-header__title">{title}</h1>
          {verified ? (
            <span className="chat-header__verified" aria-label={t(language, "profileVerifiedPill")}>
              ✓
            </span>
          ) : null}
        </div>
        {subtitle ? <p className="chat-header__city">{subtitle}</p> : null}
      </div>
    </>
  );

  return (
    <>
      <header className="chat-header">
        <div className="chat-header__top">
          <Link to="/inbox" className="work-back">
            ← {t(language, "chatBack")}
          </Link>
          {canReport || onNotInterested ? (
            <div className="chat-header__menu-wrap">
              <button
                type="button"
                className="chat-header__more"
                aria-label={t(language, "chatMoreMenu")}
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((v) => !v)}
              >
                ···
              </button>
              {menuOpen ? (
                <>
                  <div className="chat-menu-backdrop" onClick={() => setMenuOpen(false)} />
                  <div className="chat-menu" role="menu">
                    {onNotInterested ? (
                      <button
                        type="button"
                        role="menuitem"
                        className="chat-menu__item"
                        onClick={() => {
                          setMenuOpen(false);
                          onNotInterested();
                        }}
                      >
                        {t(language, "notInterested")}
                      </button>
                    ) : null}
                    {canReport ? (
                      <button
                        type="button"
                        role="menuitem"
                        className="chat-menu__item chat-menu__item--danger"
                        onClick={() => {
                          setMenuOpen(false);
                          setReportOpen(true);
                        }}
                      >
                        {t(language, "report")}
                      </button>
                    ) : null}
                  </div>
                </>
              ) : null}
            </div>
          ) : null}
        </div>

        {profileId ? (
          <Link to={`/catalog/${profileId}`} className="chat-header__who">
            {whoContent}
          </Link>
        ) : (
          <div className="chat-header__who">{whoContent}</div>
        )}
      </header>

      {reportOpen ? (
        <div className="chat-report-backdrop" onClick={() => setReportOpen(false)}>
          <div className="chat-report-sheet" onClick={(e) => e.stopPropagation()}>
            <h2 className="chat-report-sheet__title">{t(language, "reportTitle")}</h2>
            <p className="home-meta">{t(language, "reportHint")}</p>
            <div className="field">
              <textarea
                rows={3}
                value={reportReason}
                onChange={(e) => setReportReason(e.target.value)}
                placeholder={t(language, "reportPlaceholder")}
              />
            </div>
            {reportErr ? <p className="form-error">{reportErr}</p> : null}
            <div className="chat-report-sheet__actions">
              <button
                type="button"
                className="btn btn--dark"
                disabled={reportBusy || !reportReason.trim()}
                onClick={() => void submitReport()}
              >
                {t(language, "reportSend")}
              </button>
              <button
                type="button"
                className="btn btn--ghost"
                disabled={reportBusy}
                onClick={() => setReportOpen(false)}
              >
                {t(language, "writeCancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}

export function ChatThreadTabs({
  language,
  activeTab,
  onChange,
  hasProfile,
}: {
  language: Language;
  activeTab: "chat" | "profile";
  onChange: (tab: "chat" | "profile") => void;
  hasProfile: boolean;
}) {
  if (!hasProfile) return null;
  return (
    <div className="chat-tabs" role="tablist">
      <button
        type="button"
        role="tab"
        aria-selected={activeTab === "chat"}
        className={`chat-tabs__btn${activeTab === "chat" ? " is-active" : ""}`}
        onClick={() => onChange("chat")}
      >
        {t(language, "chatTabChat")}
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={activeTab === "profile"}
        className={`chat-tabs__btn${activeTab === "profile" ? " is-active" : ""}`}
        onClick={() => onChange("profile")}
      >
        {t(language, "chatTabProfile")}
      </button>
    </div>
  );
}

export function ChatCommonBlock({
  language,
  points,
}: {
  language: Language;
  points?: string[] | null;
}) {
  if (!points || points.length === 0) return null;
  return (
    <div className="chat-common">
      <span className="chat-common__title">{t(language, "chatCommonTitle")}</span>
      <ul className="chat-common__list">
        {points.map((pt, idx) => (
          <li key={idx} className="chat-common__chip">
            {pt}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ChatProfileTab({
  language,
  profileId,
  commonPoints,
}: {
  language: Language;
  profileId: number;
  commonPoints?: string[] | null;
}) {
  const [profile, setProfile] = useState<CatalogProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      setLoading(true);
      const data = await fetchCatalogProfile(profileId);
      if (!cancelled) {
        setProfile(data);
        setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [profileId]);

  if (loading) {
    return <p className="home-meta">{t(language, "saving")}</p>;
  }
  if (!profile) {
    return null;
  }

  return (
    <div className="chat-profile-tab">
      <ChatCommonBlock language={language} points={commonPoints} />
      {profile.photo_urls[0] ? (
        <div className="chat-profile-tab__photo">
          <img src={mediaUrl(profile.photo_urls[0])} alt="" />
        </div>
      ) : null}
      {profile.about ? (
        <div className="chat-profile-tab__block">
          <p className="chat-profile-tab__about">{profile.about}</p>
        </div>
      ) : null}
      <div className="chat-profile-tab__rows">
        {profile.profession ? (
          <div className="chat-profile-tab__row">
            <span>{t(language, "qProfession")}</span>
            <strong>{profile.profession}</strong>
          </div>
        ) : null}
        {profile.hobbies ? (
          <div className="chat-profile-tab__row">
            <span>{t(language, "qHobbies")}</span>
            <strong>{profile.hobbies}</strong>
          </div>
        ) : null}
        {profile.desired_partner ? (
          <div className="chat-profile-tab__row">
            <span>{t(language, "qDesired")}</span>
            <strong>{profile.desired_partner}</strong>
          </div>
        ) : null}
      </div>
      <Link to={`/catalog/${profile.id}`} className="btn btn--block btn--dark">
        {t(language, "chatProfileOpenFull")}
      </Link>
    </div>
  );
}
