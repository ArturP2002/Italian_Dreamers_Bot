import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { MatchBanner } from "../components/LikeHeart";
import { PhotoLightbox } from "../components/PhotoLightbox";
import { type Language, t } from "../i18n/messages";
import {
  fetchCatalogProfileStrict,
  mediaUrl,
  toggleCatalogLike,
  type CatalogProfile,
  type MeUser,
} from "../lib/api";

type Props = { language: Language; me?: MeUser | null };

function formatLastSeen(iso: string | null | undefined, language: Language): {
  label: string;
  online: boolean;
} | null {
  if (!iso) return null;
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return null;
  const diffMin = (Date.now() - ts) / 60_000;
  if (diffMin <= 15) {
    return { label: t(language, "profileOnlineNow"), online: true };
  }
  if (diffMin <= 24 * 60) {
    return { label: t(language, "profileSeenToday"), online: false };
  }
  if (diffMin <= 7 * 24 * 60) {
    return { label: t(language, "profileSeenRecently"), online: false };
  }
  return null;
}

function formatChildren(profile: CatalogProfile, language: Language): string {
  const hasPart = profile.has_children
    ? t(language, "profileChildrenYes")
    : t(language, "profileChildrenNo");
  let wantsPart = "";
  if (profile.wants_children === "yes") {
    wantsPart = t(language, "profileWantsChildrenYes");
  } else if (profile.wants_children === "no") {
    wantsPart = t(language, "profileWantsChildrenNo");
  } else if (profile.wants_children === "unsure" || profile.wants_children === "maybe") {
    wantsPart = t(language, "profileWantsChildrenMaybe");
  }
  return wantsPart ? `${hasPart} · ${wantsPart}` : hasPart;
}

function formatLanguages(profile: CatalogProfile, language: Language): string {
  const code = (profile.user_language || "").toLowerCase().slice(0, 2);
  if (code === "it") return t(language, "profileLangIt");
  if (code === "ru") return t(language, "profileLangRu");
  return "";
}

function parseInterests(raw: string): string[] {
  const cleaned = raw.trim();
  if (!cleaned) return [];
  const parts = cleaned
    .split(/[,;•\n]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  return parts.length > 1 ? parts : [cleaned];
}

export function CatalogProfileScreen({ language, me = null }: Props) {
  const navigate = useNavigate();
  const guest = me?.is_registered === false;
  const { id } = useParams();
  const profileId = Number(id);
  const [profile, setProfile] = useState<CatalogProfile | null>(null);
  const [loadError, setLoadError] = useState<"day_exhausted" | "missing" | null>(null);
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);

  useEffect(() => {
    if (!Number.isFinite(profileId)) return;
    let cancelled = false;
    setLoadError(null);
    setShowOriginal(false);
    void fetchCatalogProfileStrict(profileId)
      .then((data) => {
        if (!cancelled) setProfile(data);
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        setProfile(null);
        const msg = e instanceof Error ? e.message : String(e);
        setLoadError(msg.includes("day_exhausted") ? "day_exhausted" : "missing");
      });
    return () => {
      cancelled = true;
    };
  }, [profileId]);

  const handleBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
    } else {
      navigate("/catalog");
    }
  };

  if (!profile) {
    return (
      <section className="screen screen--milky">
        <button type="button" className="cprof-back" onClick={handleBack}>
          ← {t(language, "profileBack")}
        </button>
        <div className="cprof-loading">
          {loadError === "day_exhausted" ? (
            <>
              <h1 className="work-title">{t(language, "catalogDayDoneTitle")}</h1>
              <p className="home-meta">{t(language, "catalogDayDoneBody")}</p>
            </>
          ) : loadError === "missing" ? (
            <p className="home-meta">{t(language, "errorGeneric")}</p>
          ) : (
            <p className="home-meta">{t(language, "saving")}</p>
          )}
        </div>
      </section>
    );
  }

  const photos = profile.photo_urls.map((url) => mediaUrl(url)).filter(Boolean) as string[];
  const heroPhoto = photos[0] ?? null;
  const extraPhotos = photos.slice(1);
  const heightUnit = language === "it" ? "cm" : "см";
  const lastSeen = formatLastSeen(profile.last_seen_at, language);

  const hasTranslation =
    Boolean(profile.about_original?.trim()) &&
    profile.about_original?.trim() !== profile.about.trim();
  const aboutText = showOriginal && hasTranslation ? profile.about_original! : profile.about;

  const languagesText = formatLanguages(profile, language);
  const childrenText = formatChildren(profile, language);
  const interests = parseInterests(profile.hobbies || "");

  const handleToggleLike = () => {
    if (profile.is_mine || guest) return;
    void toggleCatalogLike(profile.id)
      .then((res) => {
        setProfile({ ...profile, liked: res.liked, matched: res.matched });
      })
      .catch((e: unknown) => {
        if (e instanceof Error && e.message.includes("registration_required")) {
          navigate("/profile");
        }
      });
  };

  return (
    <section className="screen screen--milky cprof-screen">
      <button type="button" className="cprof-back" onClick={handleBack}>
        ← {t(language, "profileBack")}
      </button>

      {heroPhoto ? (
        <div className="cprof-hero">
          <button
            type="button"
            className="cprof-hero__open"
            onClick={() => setLightboxIndex(0)}
            aria-label={`${profile.name} 1`}
          >
            <img src={heroPhoto} alt={profile.name} className="cprof-hero__img" />
          </button>
          <div className="cprof-hero__scrim" aria-hidden />
          <div className="cprof-hero__meta">
            {lastSeen ? (
              <div className="cprof-hero__status">
                <span
                  className={`cprof-hero__dot${lastSeen.online ? " is-online" : ""}`}
                  aria-hidden
                />
                <span>{lastSeen.label}</span>
              </div>
            ) : null}
            <h1 className="cprof-hero__name">
              <span>
                {profile.name.toUpperCase()}, {profile.age}
              </span>
              {profile.verified ? (
                <span className="cprof-hero__verified" aria-label={t(language, "catalogVerifiedOnly")}>
                  ✓
                </span>
              ) : null}
            </h1>
            <p className="cprof-hero__sub">
              {profile.city}
              {profile.country ? `, ${profile.country}` : ""}
              {profile.height_cm ? ` · ${profile.height_cm} ${heightUnit}` : ""}
            </p>
          </div>
        </div>
      ) : (
        <div className="cprof-body cprof-body--no-hero">
          <h1 className="work-title">
            {profile.name}, {profile.age}
            {profile.verified ? " ✓" : ""}
          </h1>
          <p className="home-meta">
            {profile.city}
            {profile.country ? `, ${profile.country}` : ""}
            {profile.height_cm ? ` · ${profile.height_cm} ${heightUnit}` : ""}
          </p>
        </div>
      )}

      <div className="cprof-body">
        {profile.status === "queued" ? (
          <p className="home-meta cprof-queued">{t(language, "catalogQueued")}</p>
        ) : null}

        {profile.matched ? (
          <MatchBanner
            title={t(language, "catalogMatchTitle")}
            hint={t(language, "catalogMatchHint")}
          />
        ) : null}

        {aboutText ? (
          <div className="cprof-card">
            <div className="cprof-about-head">
              <span className="cprof-label">{t(language, "catalogAbout")}</span>
              <div className="cprof-lang-toggle" role="tablist">
                <button
                  type="button"
                  role="tab"
                  aria-selected={!showOriginal}
                  className={`cprof-lang-toggle__btn${!showOriginal ? " is-active" : ""}`}
                  onClick={() => setShowOriginal(false)}
                >
                  {t(language, "profileTranslation")}
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={showOriginal}
                  className={`cprof-lang-toggle__btn${showOriginal ? " is-active" : ""}`}
                  onClick={() => setShowOriginal(true)}
                >
                  {t(language, "profileOriginal")}
                </button>
              </div>
            </div>
            <p className="cprof-about-text">{aboutText}</p>
          </div>
        ) : null}

        {profile.greeting_video_url ? (
          <div className="cprof-video-wrap">
            <span className="cprof-label cprof-video-label">
              {t(language, "profileVideoGreeting")}
            </span>
            <video
              className="cprof-video"
              src={mediaUrl(profile.greeting_video_url)}
              controls
              playsInline
              preload="metadata"
            />
          </div>
        ) : null}

        <div className="cprof-card cprof-rows">
          {profile.profession ? (
            <div className="cprof-row">
              <span className="cprof-row__icon" aria-hidden>💼</span>
              <div className="cprof-row__content">
                <span className="cprof-row__label">{t(language, "profileRowWork")}</span>
                <span className="cprof-row__value">{profile.profession}</span>
              </div>
            </div>
          ) : null}
          {profile.desired_partner ? (
            <div className="cprof-row">
              <span className="cprof-row__icon" aria-hidden>💛</span>
              <div className="cprof-row__content">
                <span className="cprof-row__label">{t(language, "profileRowLooking")}</span>
                <span className="cprof-row__value">{profile.desired_partner}</span>
              </div>
            </div>
          ) : null}
          {languagesText ? (
            <div className="cprof-row">
              <span className="cprof-row__icon" aria-hidden>🌐</span>
              <div className="cprof-row__content">
                <span className="cprof-row__label">{t(language, "profileRowLanguages")}</span>
                <span className="cprof-row__value">{languagesText}</span>
              </div>
            </div>
          ) : null}
          <div className="cprof-row">
            <span className="cprof-row__icon" aria-hidden>👶</span>
            <div className="cprof-row__content">
              <span className="cprof-row__label">{t(language, "profileRowChildren")}</span>
              <span className="cprof-row__value">{childrenText}</span>
            </div>
          </div>
        </div>

        {interests.length > 0 ? (
          <div className="cprof-card">
            <span className="cprof-label">{t(language, "profileInterests")}</span>
            <div className="cprof-chips">
              {interests.map((item, idx) => (
                <span key={`${item}-${idx}`} className="cprof-chip">
                  {item}
                </span>
              ))}
            </div>
          </div>
        ) : null}

        {extraPhotos.length > 0 ? (
          <div className="cprof-extra-photos">
            {extraPhotos.map((src, idx) => (
              <button
                key={`${src}-${idx}`}
                type="button"
                className="cprof-extra-photo"
                onClick={() => setLightboxIndex(idx + 1)}
                aria-label={`${profile.name} ${idx + 2}`}
              >
                <img src={src} alt="" loading="lazy" />
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <div className="cprof-bottom-bar">
        {!profile.is_mine && !guest ? (
          <button
            type="button"
            className={`cprof-heart-btn${profile.liked ? " is-liked" : ""}${profile.matched ? " is-matched" : ""}`}
            onClick={handleToggleLike}
            aria-label={profile.liked ? t(language, "catalogLiked") : t(language, "catalogLike")}
            aria-pressed={profile.liked}
          >
            <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
              <path
                d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"
                fill={profile.liked || profile.matched ? "#d9383a" : "#ffffff"}
                stroke={profile.liked || profile.matched ? "#d9383a" : "rgba(26, 21, 17, 0.45)"}
                strokeWidth="1.8"
              />
            </svg>
          </button>
        ) : null}

        {profile.is_mine ? (
          <div className="cprof-bottom-status">{t(language, "catalogMine")}</div>
        ) : profile.already_written && profile.active_request_id ? (
          <Link to={`/inbox/${profile.active_request_id}`} className="cprof-write-btn">
            {t(language, "catalogOpenLetter")}
          </Link>
        ) : profile.already_written ? (
          <div className="cprof-bottom-status">{t(language, "catalogAlreadyWritten")}</div>
        ) : (
          <Link to={`/write/${profile.id}`} className="cprof-write-btn">
            {t(language, "catalogWrite")}
          </Link>
        )}
      </div>

      {lightboxIndex != null ? (
        <PhotoLightbox
          urls={photos}
          index={lightboxIndex}
          onClose={() => setLightboxIndex(null)}
          onIndexChange={setLightboxIndex}
          closeLabel="×"
        />
      ) : null}
    </section>
  );
}
