import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import {
  ChatCommonBlock,
  ChatProfileTab,
  ChatThreadHeader,
  ChatThreadTabs,
} from "../components/ChatThreadChrome";
import { type Language, t, tf } from "../i18n/messages";
import {
  fetchChat,
  sendChatMessage,
  shareTelegram,
  type ChatMessageItem,
  type ChatThread,
  type MeUser,
} from "../lib/api";
import { counterpartIsMale, openTelegramUrl } from "../lib/writePath";

type Props = { language: Language; me: MeUser | null };

export function ChatScreen({ language, me }: Props) {
  const { id } = useParams();
  const requestId = Number(id);
  const [thread, setThread] = useState<ChatThread | null>(null);
  const [activeTab, setActiveTab] = useState<"chat" | "profile">("chat");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [shareBusy, setShareBusy] = useState(false);
  const [showOriginal, setShowOriginal] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const reload = async () => {
    if (!Number.isFinite(requestId)) return;
    const data = await fetchChat(requestId);
    setThread(data);
  };

  useEffect(() => {
    void reload();
    const timer = window.setInterval(() => void reload(), 8000);
    return () => window.clearInterval(timer);
  }, [requestId]);

  useEffect(() => {
    if (activeTab === "chat") {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [thread?.messages.length, thread?.peer_shared_telegram, activeTab]);

  const onSend = async () => {
    if (!text.trim() || !Number.isFinite(requestId)) return;
    setBusy(true);
    setError(null);
    const draft = text.trim();
    setText("");
    try {
      const msg = await sendChatMessage(requestId, draft);
      setThread((prev) => (prev ? { ...prev, messages: [...prev.messages, msg] } : prev));
    } catch {
      setError(t(language, "errorGeneric"));
      setText(draft);
    } finally {
      setBusy(false);
    }
  };

  const notify = (message: string) => {
    const tg = window.Telegram?.WebApp;
    if (tg?.showAlert) tg.showAlert(message);
    else window.alert(message);
  };

  const onShareTelegram = async () => {
    if (!thread || shareBusy) return;
    if (!thread.can_share_telegram) {
      notify(t(language, "giveTelegramNoUsername"));
      return;
    }
    setShareBusy(true);
    setError(null);
    try {
      await shareTelegram(requestId);
      await reload();
    } catch {
      setError(t(language, "errorGeneric"));
    } finally {
      setShareBusy(false);
    }
  };

  const name = thread?.counterpart_name ?? "";
  const peerLink = thread?.peer_telegram_link ?? thread?.counterpart_telegram_link ?? null;
  const canGiveTelegram = Boolean(thread && !thread.profile_deleted && !thread.i_shared_telegram);

  return (
    <section className="screen screen--milky chat-screen">
      <ChatThreadHeader
        language={language}
        requestId={requestId}
        name={name}
        age={thread?.counterpart_age}
        city={thread?.counterpart_city}
        heightCm={thread?.counterpart_height_cm}
        verified={thread?.counterpart_verified}
        photoUrl={thread?.counterpart_photo_url}
        profileId={thread?.counterpart_profile_id}
        canReport={Boolean(thread)}
        onReportSent={(msg) => setInfo(msg)}
      />

      <ChatThreadTabs
        language={language}
        activeTab={activeTab}
        onChange={setActiveTab}
        hasProfile={Boolean(thread?.counterpart_profile_id)}
      />

      {activeTab === "profile" && thread?.counterpart_profile_id ? (
        <ChatProfileTab
          language={language}
          profileId={thread.counterpart_profile_id}
          commonPoints={thread.common_points}
        />
      ) : (
        <>
          <ChatCommonBlock language={language} points={thread?.common_points} />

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

          <div className="chat-stream">
            {!thread?.messages.length ? (
              <p className="home-meta">{t(language, "chatEmpty")}</p>
            ) : null}
            {thread?.messages.map((m: ChatMessageItem) => {
              const original = m.text;
              const translated = m.text_translated || m.text;
              const hasPair = Boolean(m.text_translated && m.text_translated !== m.text);
              const primary = m.is_mine || showOriginal ? original : translated;
              const secondary =
                !m.is_mine && hasPair ? (showOriginal ? translated : original) : null;
              return (
                <div key={m.id} className={`chat-bubble ${m.is_mine ? "is-mine" : "is-theirs"}`}>
                  <p className="chat-bubble__text">{primary}</p>
                  {secondary ? <p className="chat-bubble__translation">{secondary}</p> : null}
                </div>
              );
            })}

            {thread?.peer_shared_telegram && peerLink ? (
              <div className="tg-peer-block">
                <strong>
                  {tf(language, counterpartIsMale(me) ? "peerGaveTelegramM" : "peerGaveTelegramF", {
                    name,
                  })}
                </strong>
                <p>{t(language, "peerGaveTelegramHint")}</p>
                <button
                  type="button"
                  className="btn btn--white btn--pill"
                  onClick={() => openTelegramUrl(peerLink)}
                >
                  {t(language, "writeInTelegram")}
                </button>
              </div>
            ) : null}

            <div ref={bottomRef} />
          </div>

          {info ? <p className="home-meta">{info}</p> : null}
          {error ? <p className="form-error">{error}</p> : null}

          {canGiveTelegram ? (
            <button
              type="button"
              className="tg-give"
              disabled={shareBusy}
              onClick={() => void onShareTelegram()}
            >
              <span className="tg-give__text">
                <strong>{t(language, "giveTelegram")}</strong>
                <span>{tf(language, "giveTelegramHint", { name })}</span>
              </span>
              <span className="tg-give__chevron" aria-hidden>
                ›
              </span>
            </button>
          ) : thread?.i_shared_telegram ? (
            <p className="tg-given-note">{t(language, "giveTelegramDone")}</p>
          ) : null}

          {thread?.profile_deleted ? (
            <p className="chat-closed-note">{t(language, "chatProfileDeletedNote")}</p>
          ) : (
            <form
              className="chat-composer"
              onSubmit={(e) => {
                e.preventDefault();
                void onSend();
              }}
            >
              <input
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={t(language, "chatPlaceholder")}
                disabled={busy || !thread?.can_send}
              />
              <button
                type="submit"
                className="chat-composer__send chat-composer__send--gold"
                aria-label={t(language, "chatSend")}
                disabled={busy || !text.trim()}
              >
                ↑
              </button>
            </form>
          )}
        </>
      )}
    </section>
  );
}
