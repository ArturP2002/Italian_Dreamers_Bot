import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { type Language, type MessageKey, t, tf } from "../i18n/messages";
import {
  fetchInbox,
  hideMessage,
  mediaUrl,
  rejectMessage,
  type MeUser,
  type MessageRequestItem,
} from "../lib/api";
import { counterpartIsMale, openTelegramUrl } from "../lib/writePath";
import { ensureWriteAccess } from "../lib/writeAccess";

type Props = {
  language: Language;
  me: MeUser | null;
  onMeRefresh?: () => void;
};

type Pill = { key: MessageKey; tone: "plum" | "beige" | "green" };

function pillFor(item: MessageRequestItem, me: MeUser | null): Pill {
  if (item.moved_to_telegram) return { key: "movedToTelegram", tone: "green" };
  if (item.profile_deleted) return { key: "inboxStatusProfileDeleted", tone: "beige" };
  const answered: MessageKey = counterpartIsMale(me) ? "inboxStatusAnsweredM" : "inboxStatusAnsweredF";
  if (item.direction === "incoming") {
    switch (item.status) {
      case "pending":
        return { key: "inboxStatusNewIncoming", tone: "plum" };
      case "expired":
        return { key: "inboxStatusExpired", tone: "beige" };
      case "rejected":
        return { key: "inboxStatusRejected", tone: "beige" };
      default:
        return { key: "inboxStatusChatting", tone: "beige" };
    }
  }
  switch (item.status) {
    case "pending":
      return { key: "inboxStatusWaiting", tone: "beige" };
    case "replied":
    case "unlocked":
    case "chatting":
      return { key: answered, tone: "plum" };
    case "expired":
      return { key: "inboxStatusRefunded", tone: "beige" };
    case "rejected":
      return { key: "inboxStatusRejected", tone: "beige" };
    default:
      return { key: "inboxStatusWaiting", tone: "beige" };
  }
}

function cardTitle(item: MessageRequestItem): string {
  if (item.direction === "incoming") {
    return `${item.sender_name ?? "—"}, ${item.sender_age ?? "—"}`;
  }
  if (item.profile_deleted) return item.profile_name ?? "—";
  return `${item.profile_name ?? "—"}, ${item.profile_age ?? "—"}`;
}

function cardPhoto(item: MessageRequestItem): string | null {
  if (item.direction === "incoming") return item.sender_photo_url;
  return item.profile_photo_url;
}

function cardCity(item: MessageRequestItem): string | null {
  if (item.counterpart_city) return item.counterpart_city;
  if (item.direction === "incoming") return item.sender_city ?? null;
  return item.profile_city ?? null;
}

function formatTime(iso: string | null | undefined, language: Language): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const now = new Date();
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate();
  const locale = language === "it" ? "it-IT" : "ru-RU";
  if (sameDay) {
    return d.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  }
  return d.toLocaleDateString(locale, { day: "numeric", month: "short" });
}

function previewText(item: MessageRequestItem, language: Language): string {
  if (item.content_locked) {
    return t(language, "inboxLockedPreview");
  }
  const showTranslated = language === "ru" || language === "it";
  if (item.direction === "incoming") {
    return (showTranslated && item.text_translated) || item.text;
  }
  if (item.status === "replied") {
    return t(language, "letterReplyHidden");
  }
  if (item.reply_text) {
    return (showTranslated && item.reply_text_translated) || item.reply_text;
  }
  return item.text;
}

function itemPath(item: MessageRequestItem): string {
  return item.can_chat ? `/chat/${item.id}` : `/inbox/${item.id}`;
}

const SWIPE_OPEN = -88;
const SWIPE_THRESHOLD = -48;

function SwipeRow({
  hideLabel,
  onHide,
  children,
}: {
  hideLabel: string;
  onHide: () => void;
  children: ReactNode;
}) {
  const [offset, setOffset] = useState(0);
  const [dragging, setDragging] = useState(false);
  const startRef = useRef<{ x: number; y: number; base: number } | null>(null);
  const movedRef = useRef(false);
  const lockedRef = useRef<"x" | "y" | null>(null);

  const onTouchStart = (e: React.TouchEvent) => {
    const touch = e.touches[0];
    startRef.current = { x: touch.clientX, y: touch.clientY, base: offset };
    movedRef.current = false;
    lockedRef.current = null;
    setDragging(true);
  };

  const onTouchMove = (e: React.TouchEvent) => {
    const start = startRef.current;
    if (!start) return;
    const touch = e.touches[0];
    const dx = touch.clientX - start.x;
    const dy = touch.clientY - start.y;
    if (!lockedRef.current) {
      if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
      lockedRef.current = Math.abs(dx) > Math.abs(dy) ? "x" : "y";
    }
    if (lockedRef.current !== "x") return;
    movedRef.current = true;
    setOffset(Math.max(SWIPE_OPEN, Math.min(0, start.base + dx)));
  };

  const onTouchEnd = () => {
    startRef.current = null;
    setDragging(false);
    if (lockedRef.current === "x") setOffset((o) => (o <= SWIPE_THRESHOLD ? SWIPE_OPEN : 0));
  };

  return (
    <div className="swipe-row">
      <button type="button" className="swipe-row__action" onClick={onHide} tabIndex={offset === 0 ? -1 : 0}>
        {hideLabel}
      </button>
      <div
        className={`swipe-row__content${dragging ? " is-dragging" : ""}`}
        style={{ transform: `translateX(${offset}px)` }}
        onTouchStart={onTouchStart}
        onTouchMove={onTouchMove}
        onTouchEnd={onTouchEnd}
        onTouchCancel={onTouchEnd}
        onClickCapture={(e) => {
          if (movedRef.current) {
            e.preventDefault();
            e.stopPropagation();
            movedRef.current = false;
          } else if (offset !== 0) {
            e.preventDefault();
            e.stopPropagation();
            setOffset(0);
          }
        }}
      >
        {children}
      </div>
    </div>
  );
}

export function InboxScreen({ language, me, onMeRefresh }: Props) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [items, setItems] = useState<MessageRequestItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<"new" | "chats">("new");
  const tabInitializedRef = useRef(false);
  const [tgCollapsed, setTgCollapsed] = useState(false);
  const [notifBusy, setNotifBusy] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      setLoading(true);
      const data = await fetchInbox();
      if (cancelled) return;
      const list = data?.items ?? [];
      setItems(list);
      if (!tabInitializedRef.current) {
        const hasNew = list.some(
          (i) => i.direction === "incoming" && !i.can_chat && !i.moved_to_telegram,
        );
        setTab(hasNew ? "new" : "chats");
        tabInitializedRef.current = true;
      }
      setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [pathname]);

  const onHide = useCallback(async (id: number) => {
    let snapshot: MessageRequestItem[] = [];
    setItems((prev) => {
      snapshot = prev;
      return prev.filter((i) => i.id !== id);
    });
    try {
      await hideMessage(id);
    } catch {
      setItems(snapshot);
    }
  }, []);

  const onNotInterested = useCallback(async (item: MessageRequestItem) => {
    setBusyId(item.id);
    let snapshot: MessageRequestItem[] = [];
    setItems((prev) => {
      snapshot = prev;
      return prev.filter((i) => i.id !== item.id);
    });
    try {
      if (item.can_reject) {
        await rejectMessage(item.id);
      } else {
        await hideMessage(item.id);
      }
    } catch {
      try {
        await hideMessage(item.id);
      } catch {
        setItems(snapshot);
      }
    } finally {
      setBusyId(null);
    }
  }, []);

  const onEnableNotifications = async () => {
    setNotifBusy(true);
    try {
      await ensureWriteAccess();
      onMeRefresh?.();
    } finally {
      setNotifBusy(false);
    }
  };

  const newItems = items.filter(
    (i) => i.direction === "incoming" && !i.can_chat && !i.moved_to_telegram,
  );
  const activeChats = items.filter(
    (i) => !(i.direction === "incoming" && !i.can_chat && !i.moved_to_telegram) && !i.moved_to_telegram,
  );
  const inTelegram = items.filter((i) => i.moved_to_telegram);
  const chatsCount = activeChats.length + inTelegram.length;
  const showNotifChip = me !== null && !me.bot_write_access;

  const renderRow = (item: MessageRequestItem, opts: { moved?: boolean; isNew?: boolean }) => {
    const moved = Boolean(opts.moved);
    const isNew = Boolean(opts.isNew);
    const pill = pillFor(item, me);
    const photo = cardPhoto(item);
    const city = cardCity(item);
    const timeLabel = formatTime(item.responded_at || item.created_at, language);
    const initial = (item.direction === "incoming" ? item.sender_name : item.profile_name) || "?";
    const tgLink = moved ? item.counterpart_telegram_link : null;

    return (
      <li key={item.id}>
        <SwipeRow hideLabel={t(language, "hideThread")} onHide={() => void onHide(item.id)}>
          <div className={`inbox-card-wrap${moved ? " inbox-card--moved" : ""}`}>
            <div
              className="inbox-card__photo"
              role={item.counterpart_profile_id ? "link" : undefined}
              onClick={() => {
                if (item.counterpart_profile_id) {
                  navigate(`/catalog/${item.counterpart_profile_id}`);
                } else {
                  navigate(itemPath(item));
                }
              }}
            >
              {photo ? <img src={mediaUrl(photo)} alt="" /> : <span>{initial.slice(0, 1)}</span>}
            </div>
            <div className="inbox-card__right">
              <Link to={itemPath(item)} className="inbox-card__main">
                <div className="inbox-card__top">
                  <div className="inbox-card__who">
                    <strong
                      role={item.counterpart_profile_id ? "link" : undefined}
                      onClick={(e) => {
                        if (!item.counterpart_profile_id) return;
                        e.preventDefault();
                        e.stopPropagation();
                        navigate(`/catalog/${item.counterpart_profile_id}`);
                      }}
                    >
                      {cardTitle(item)}
                    </strong>
                    {city ? <span className="inbox-card__city">· {city}</span> : null}
                  </div>
                  {timeLabel ? <span className="inbox-card__time">{timeLabel}</span> : null}
                </div>
                {!isNew ? (
                  <div className="inbox-card__meta">
                    <span className={`inbox-card__status inbox-card__status--${pill.tone}`}>
                      {t(language, pill.key)}
                    </span>
                  </div>
                ) : null}
                {moved ? (
                  tgLink ? (
                    <span
                      role="link"
                      tabIndex={0}
                      className="inbox-card__tg-link"
                      onClick={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        openTelegramUrl(tgLink);
                      }}
                    >
                      {t(language, "openInTelegram")}
                    </span>
                  ) : null
                ) : (
                  <p className="inbox-card__preview">{previewText(item, language)}</p>
                )}
              </Link>

              {isNew && !item.content_locked ? (
                <div className="inbox-card__actions">
                  <button
                    type="button"
                    className="btn btn--gold inbox-card__btn"
                    disabled={busyId === item.id}
                    onClick={() => navigate(itemPath(item))}
                  >
                    {t(language, "inboxReplyBtn")}
                  </button>
                  <button
                    type="button"
                    className="btn btn--dark inbox-card__btn"
                    disabled={busyId === item.id}
                    onClick={() => void onNotInterested(item)}
                  >
                    {t(language, "notInterested")}
                  </button>
                </div>
              ) : null}
            </div>
          </div>
        </SwipeRow>
      </li>
    );
  };

  return (
    <section className="screen screen--milky">
      <Link to="/" className="work-back work-back--sticky">
        ← {t(language, "backHome")}
      </Link>
      <h1 className="work-title">{t(language, "inboxTitle")}</h1>

      {newItems.length > 0 ? (
        <p className="inbox-subtitle">{tf(language, "inboxWroteYou", { n: newItems.length })}</p>
      ) : null}

      {(me?.unread_locked_count ?? 0) > 0 && !me?.has_unlimited ? (
        <p className="inbox-locked-banner">
          {tf(language, "inboxLockedBanner", { n: me?.unread_locked_count ?? 0 })}{" "}
          <Link to="/credits">{t(language, "waitingPlusCta")}</Link>
        </p>
      ) : null}

      {showNotifChip ? (
        <button
          type="button"
          className="chip chip--plum"
          disabled={notifBusy}
          onClick={() => void onEnableNotifications()}
        >
          🔔 {t(language, "enableNotifications")}
        </button>
      ) : null}

      <div className="likes-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "new"}
          className={`likes-tab${tab === "new" ? " is-active" : ""}`}
          onClick={() => setTab("new")}
        >
          <span>{tf(language, "inboxTabNew", { n: "" }).replace(/\s*\(\s*\)\s*$/, "").trim()}</span>
          <span className="likes-tab__count">{newItems.length}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "chats"}
          className={`likes-tab${tab === "chats" ? " is-active" : ""}`}
          onClick={() => setTab("chats")}
        >
          <span>{tf(language, "inboxTabChats", { n: "" }).replace(/\s*\(\s*\)\s*$/, "").trim()}</span>
          <span className="likes-tab__count">{chatsCount}</span>
        </button>
      </div>

      {loading ? <p className="home-meta">{t(language, "saving")}</p> : null}

      {!loading && items.length === 0 ? (
        <p className="work-body">{t(language, "inboxEmpty")}</p>
      ) : null}

      {!loading && tab === "new" ? (
        newItems.length > 0 ? (
          <ul className="inbox-list">
            {newItems.map((item) => renderRow(item, { isNew: true }))}
          </ul>
        ) : (
          items.length > 0 ? <p className="work-body">{t(language, "inboxEmpty")}</p> : null
        )
      ) : null}

      {!loading && tab === "chats" ? (
        <>
          {activeChats.length > 0 ? (
            <ul className="inbox-list">
              {activeChats.map((item) => renderRow(item, { moved: false }))}
            </ul>
          ) : null}

          {inTelegram.length > 0 ? (
            <div className="inbox-section">
              <div className="inbox-section__head">
                <h2 className="inbox-section__title">
                  {tf(language, "inboxSectionTelegram", { n: inTelegram.length })}
                </h2>
                <button
                  type="button"
                  className="inbox-section__toggle"
                  aria-expanded={!tgCollapsed}
                  onClick={() => setTgCollapsed((v) => !v)}
                >
                  {t(language, tgCollapsed ? "inboxExpand" : "inboxCollapse")}
                </button>
              </div>
              {!tgCollapsed ? (
                <ul className="inbox-list">
                  {inTelegram.map((item) => renderRow(item, { moved: true }))}
                </ul>
              ) : null}
            </div>
          ) : null}

          {activeChats.length === 0 && inTelegram.length === 0 && items.length > 0 ? (
            <p className="work-body">{t(language, "inboxEmpty")}</p>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
