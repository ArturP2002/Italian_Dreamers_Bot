import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ChatCommonBlock,
  ChatProfileTab,
  ChatThreadHeader,
  ChatThreadTabs,
} from "../components/ChatThreadChrome";
import { type Language, t, tf } from "../i18n/messages";
import {
  fetchMessage,
  hideMessage,
  rejectMessage,
  replyMessage,
  unlockMessage,
  type MessageRequestItem,
} from "../lib/api";

type Props = { language: Language; onCreditsChange?: () => void };

export function MessageCardScreen({ language, onCreditsChange }: Props) {
  const { id } = useParams();
  const navigate = useNavigate();
  const requestId = Number(id);
  const [item, setItem] = useState<MessageRequestItem | null>(null);
  const [activeTab, setActiveTab] = useState<"chat" | "profile">("chat");
  const [showOriginal, setShowOriginal] = useState(false);
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const reload = async () => {
    if (!Number.isFinite(requestId)) return;
    const data = await fetchMessage(requestId);
    setItem(data);
  };

  useEffect(() => {
    void reload();
  }, [requestId]);

  if (!item) {
    return (
      <section className="screen screen--milky">
        <Link to="/inbox" className="work-back work-back--sticky">
          ← {t(language, "back")}
        </Link>
        <p className="home-meta">{t(language, "saving")}</p>
      </section>
    );
  }

  const isIncoming = item.direction === "incoming";
  const letterHasPair = Boolean(item.text_translated && item.text_translated !== item.text);
  const letterText = showOriginal ? item.text : item.text_translated || item.text;
  const letterSecondary =
    letterHasPair ? (showOriginal ? item.text_translated : item.text) : null;
  const replyHasPair = Boolean(
    item.reply_text && item.reply_text_translated && item.reply_text_translated !== item.reply_text,
  );
  const replyShown = showOriginal
    ? item.reply_text
    : item.reply_text_translated || item.reply_text;
  const replySecondary =
    replyHasPair && item.reply_text
      ? showOriginal
        ? item.reply_text_translated
        : item.reply_text
      : null;

  const onNotInterested = async () => {
    setBusy(true);
    setError(null);
    try {
      if (item.can_reject) {
        await rejectMessage(item.id);
      } else {
        await hideMessage(item.id);
      }
      navigate("/inbox", { replace: true });
    } catch {
      try {
        await hideMessage(item.id);
        navigate("/inbox", { replace: true });
      } catch {
        setError(t(language, "errorGeneric"));
      }
    } finally {
      setBusy(false);
    }
  };

  const onReply = async () => {
    if (!reply.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await replyMessage(item.id, reply.trim());
      setItem(updated);
      setReply("");
      if (updated.can_chat) {
        navigate(`/chat/${updated.id}`, { replace: true });
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : "";
      if (msg.includes("contact_forbidden")) setError(t(language, "contactForbidden"));
      else setError(t(language, "errorGeneric"));
    } finally {
      setBusy(false);
    }
  };

  const onUnlock = async () => {
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      const updated = await unlockMessage(item.id);
      setItem(updated);
      onCreditsChange?.();
      navigate(`/chat/${item.id}`, { replace: true });
    } catch (e) {
      const msg = e instanceof Error ? e.message : "";
      if (msg.includes("need_plus") || msg.includes("no_credits") || msg.includes("402")) {
        setError(null);
        setInfo(t(language, "unlockNeedPlus"));
      } else {
        setError(t(language, "errorGeneric"));
      }
    } finally {
      setBusy(false);
    }
  };

  const openTg = () => {
    const link = item.counterpart_telegram_link;
    if (!link) return;
    const tg = window.Telegram?.WebApp as { openTelegramLink?: (u: string) => void } | undefined;
    if (tg?.openTelegramLink) tg.openTelegramLink(link);
    else window.open(link, "_blank");
  };

  const photo = isIncoming ? item.sender_photo_url : item.profile_photo_url;
  const counterpartName = isIncoming ? (item.sender_name ?? "—") : (item.profile_name ?? "—");
  const counterpartAge = isIncoming ? item.sender_age : item.profile_deleted ? null : item.profile_age;
  const counterpartCity = item.counterpart_city ?? (isIncoming ? item.sender_city : item.profile_city);

  const canReport =
    isIncoming ||
    item.status === "replied" ||
    item.status === "unlocked" ||
    item.status === "chatting";

  const canDismiss = isIncoming && !item.can_chat && !item.content_locked;

  return (
    <section className="screen screen--milky chat-screen">
      <ChatThreadHeader
        language={language}
        requestId={item.id}
        name={counterpartName}
        age={counterpartAge}
        city={counterpartCity}
        heightCm={item.counterpart_height_cm}
        verified={item.counterpart_verified}
        photoUrl={photo}
        profileId={item.counterpart_profile_id}
        canReport={canReport}
        onNotInterested={canDismiss ? () => void onNotInterested() : undefined}
        onReportSent={(msg) => setInfo(msg)}
      />

      <ChatThreadTabs
        language={language}
        activeTab={activeTab}
        onChange={setActiveTab}
        hasProfile={Boolean(item.counterpart_profile_id)}
      />

      {activeTab === "profile" && item.counterpart_profile_id ? (
        <ChatProfileTab
          language={language}
          profileId={item.counterpart_profile_id}
          commonPoints={item.common_points}
        />
      ) : (
        <>
          <ChatCommonBlock language={language} points={item.common_points} />

          {!item.content_locked ? (
            <div className="chat-toggle">
              <button
                type="button"
                className={!showOriginal ? "is-active" : ""}
                onClick={() => setShowOriginal(false)}
              >
                {t(language, "showTranslation")}
              </button>
              <button
                type="button"
                className={showOriginal ? "is-active" : ""}
                onClick={() => setShowOriginal(true)}
              >
                {t(language, "showOriginal")}
              </button>
            </div>
          ) : null}

          <div className="chat-stream">
            {item.profile_deleted ? (
              <p className="letter-card__notice">{t(language, "profileDeletedNote")}</p>
            ) : null}

            {item.status === "expired" ? (
              <p className="letter-card__notice">
                {t(language, isIncoming ? "letterExpiredIncoming" : "letterExpiredOutgoing")}
              </p>
            ) : null}

            {!item.content_locked && letterText ? (
              <div className={`chat-bubble ${isIncoming ? "is-theirs" : "is-mine"}`}>
                <p className="chat-bubble__text">{letterText}</p>
                {letterSecondary ? (
                  <p className="chat-bubble__translation">{letterSecondary}</p>
                ) : null}
              </div>
            ) : null}

            {!isIncoming && item.status === "pending" && !item.profile_deleted ? (
              <p className="home-meta">{t(language, "writePushHint")}</p>
            ) : null}

            {!isIncoming && item.can_unlock ? (
              <p className="letter-card__notice">{t(language, "letterReplyHidden")}</p>
            ) : null}

            {replyShown ? (
              <div className={`chat-bubble ${isIncoming ? "is-mine" : "is-theirs"}`}>
                <p className="chat-bubble__text">{replyShown}</p>
                {replySecondary ? (
                  <p className="chat-bubble__translation">{replySecondary}</p>
                ) : null}
              </div>
            ) : null}

            {item.content_locked ? (
              <div className="letter-card__actions letter-card__pay">
                <h2 className="work-title" style={{ fontSize: 24 }}>
                  {t(language, "inboxLockedTitle")}
                </h2>
                <p className="work-body">{t(language, "inboxLockedHint")}</p>
                <Link to="/credits" className="btn btn--block btn--plum btn--pill">
                  {t(language, "waitingPlusCta")}
                </Link>
              </div>
            ) : null}

            {item.can_unlock ? (
              <div className="letter-card__actions letter-card__pay">
                <h2 className="work-title" style={{ fontSize: 24 }}>
                  {t(language, "unlockTitle")}
                </h2>
                <p className="work-body">{t(language, "unlockHint")}</p>
                {item.has_unlimited || (item.gift_credits_left ?? 0) > 0 ? (
                  <button
                    type="button"
                    className="btn btn--block btn--plum btn--pill"
                    disabled={busy}
                    onClick={() => void onUnlock()}
                  >
                    {item.has_unlimited
                      ? t(language, "unlockUnlimited")
                      : tf(language, "unlockWithGift", { n: item.gift_credits_left ?? 0 })}
                  </button>
                ) : (
                  <Link to="/credits" className="btn btn--block btn--plum btn--pill">
                    {t(language, "unlockNeedPlus")}
                  </Link>
                )}
              </div>
            ) : null}

            {item.can_chat ? (
              <div className="letter-card__actions">
                <Link to={`/chat/${item.id}`} className="btn btn--block btn--dark">
                  {t(language, "openChat")}
                </Link>
                {item.counterpart_telegram_link ? (
                  <button type="button" className="btn btn--block btn--ghost" onClick={openTg}>
                    {t(language, "openTelegram")}
                  </button>
                ) : null}
              </div>
            ) : null}
          </div>

          {info ? <p className="home-meta">{info}</p> : null}
          {error ? <p className="form-error">{error}</p> : null}

          {item.can_reply ? (
            <form
              className="chat-composer"
              onSubmit={(e) => {
                e.preventDefault();
                void onReply();
              }}
            >
              <input
                value={reply}
                onChange={(e) => setReply(e.target.value)}
                placeholder={t(language, "replyPlaceholder")}
                disabled={busy}
              />
              <button
                type="submit"
                className="chat-composer__send chat-composer__send--gold"
                aria-label={t(language, "sendReply")}
                disabled={busy || !reply.trim()}
              >
                ↑
              </button>
            </form>
          ) : null}
        </>
      )}
    </section>
  );
}
