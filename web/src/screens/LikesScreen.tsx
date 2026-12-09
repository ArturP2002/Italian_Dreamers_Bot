import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LikeHeart } from "../components/LikeHeart";
import { type Language, t, tf } from "../i18n/messages";
import { fetchLikes, mediaUrl, toggleCatalogLike, type CatalogCard, type MeUser } from "../lib/api";

type Props = { language: Language; me?: MeUser | null };
type Kind = "sent" | "received";

function peopleCountLabel(n: number, language: Language): string {
  if (language === "it") {
    return n === 1 ? "1 persona" : `${n} persone`;
  }
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) {
    return `${n} человека`;
  }
  return `${n} человек`;
}

export function LikesScreen({ language, me = null }: Props) {
  const [kind, setKind] = useState<Kind>("received");
  const [receivedItems, setReceivedItems] = useState<CatalogCard[]>([]);
  const [sentItems, setSentItems] = useState<CatalogCard[]>([]);

  useEffect(() => {
    let active = true;
    void Promise.all([fetchLikes("received"), fetchLikes("sent")]).then(([rec, sent]) => {
      if (!active) return;
      setReceivedItems(rec.items);
      setSentItems(sent.items);
    });
    return () => {
      active = false;
    };
  }, []);

  const items = kind === "received" ? receivedItems : sentItems;
  const isMale = me?.gender === "male";
  const sentTabLabel = t(language, isMale ? "likesSentMale" : "likesSent");
  const subtitleKey =
    kind === "received"
      ? "likesSubtitleReceived"
      : isMale
        ? "likesSubtitleSentMale"
        : "likesSubtitleSent";

  const handleToggle = (item: CatalogCard) => {
    void toggleCatalogLike(item.id).then((res) => {
      setReceivedItems((prev) =>
        prev.map((p) => (p.id === item.id ? { ...p, liked: res.liked, matched: res.matched } : p)),
      );
      setSentItems((prev) => {
        if (res.liked) {
          const exists = prev.some((p) => p.id === item.id);
          if (exists) {
            return prev.map((p) =>
              p.id === item.id ? { ...p, liked: true, matched: res.matched } : p,
            );
          }
          return [{ ...item, liked: true, matched: res.matched }, ...prev];
        }
        return prev.filter((p) => p.id !== item.id);
      });
    });
  };

  return (
    <section className="screen screen--milky">
      <Link to="/" className="work-back work-back--sticky">
        ← {t(language, "backHome")}
      </Link>
      <h1 className="work-title likes-title">{t(language, "likesTitle")}</h1>
      {items.length > 0 ? (
        <p className="likes-subtitle">
          {tf(language, subtitleKey, { count: peopleCountLabel(items.length, language) })}
        </p>
      ) : null}

      <div className="likes-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={kind === "received"}
          className={`likes-tab${kind === "received" ? " is-active" : ""}`}
          onClick={() => setKind("received")}
        >
          <span>{t(language, "likesReceived")}</span>
          <span className="likes-tab__count">{receivedItems.length}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={kind === "sent"}
          className={`likes-tab${kind === "sent" ? " is-active" : ""}`}
          onClick={() => setKind("sent")}
        >
          <span>{sentTabLabel}</span>
          <span className="likes-tab__count">{sentItems.length}</span>
        </button>
      </div>

      <div className="catalog-grid">
        {items.map((item, i) =>
          item.id ? (
            <div key={item.id} className="catalog-card">
              <div className="catalog-card__media">
                <Link to={`/catalog/${item.id}`} className="catalog-card__photo-link" tabIndex={-1}>
                  {item.photo_urls[0] ? (
                    <img src={mediaUrl(item.photo_urls[0])} alt="" />
                  ) : (
                    <div className="catalog-card__ph" />
                  )}
                </Link>
                {item.verified ? (
                  <span className="catalog-card__badge catalog-card__badge--verified" aria-hidden>
                    ✓
                  </span>
                ) : null}
                <LikeHeart
                  liked={item.liked || kind === "sent"}
                  matched={item.matched}
                  className="like-heart--card-br"
                  aria-label={t(language, "catalogLike")}
                  onClick={() => handleToggle(item)}
                />
              </div>
              <Link to={`/catalog/${item.id}`} className="catalog-card__link">
                {item.matched ? (
                  <span className="likes-match-pill">{t(language, "catalogMatch")}</span>
                ) : null}
                <strong>
                  {item.name}
                  {item.age ? `, ${item.age}` : ""}
                </strong>
                <span>{item.city}</span>
              </Link>
            </div>
          ) : (
            <div key={`anon-${i}`} className="catalog-card">
              <div className="catalog-card__media">
                <div className="catalog-card__ph" />
              </div>
              <div className="catalog-card__link">
                {item.matched ? (
                  <span className="likes-match-pill">{t(language, "catalogMatch")}</span>
                ) : null}
                <strong>{item.name}</strong>
              </div>
            </div>
          ),
        )}
      </div>

      {items.length > 0 ? (
        <p className="likes-grid-hint">{t(language, "likesGridHint")}</p>
      ) : (
        <div className="likes-empty">
          <span className="likes-empty__icon" aria-hidden>
            ♡
          </span>
          <strong>{t(language, "likesEmpty")}</strong>
          <p>{t(language, "likesEmptyHint")}</p>
        </div>
      )}
    </section>
  );
}
