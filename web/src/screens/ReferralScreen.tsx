import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { homeAssets } from "../assets/backgrounds";
import { type Language, t } from "../i18n/messages";
import { fetchReferral, type ReferralInfo } from "../lib/api";

type Props = { language: Language };

export function ReferralScreen({ language }: Props) {
  const [info, setInfo] = useState<ReferralInfo | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    void fetchReferral().then(setInfo);
  }, []);

  const onCopy = async () => {
    if (!info?.link) return;
    try {
      await navigator.clipboard.writeText(info.link);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const onShare = () => {
    if (!info?.link) return;
    const url = `https://t.me/share/url?url=${encodeURIComponent(info.link)}&text=${encodeURIComponent(
      t(language, "referralShareText"),
    )}`;
    const tg = window.Telegram?.WebApp;
    if (tg?.openTelegramLink) tg.openTelegramLink(url);
    else window.open(url, "_blank", "noopener");
  };

  const invited = info?.invited_count ?? 0;
  const withPlus = info?.plus_invited_count ?? 0;
  const topDays = info?.top_days_earned ?? 0;

  return (
    <section className="screen screen--milky referral-screen">
      <Link to="/" className="work-back work-back--sticky">
        ← {t(language, "backHome")}
      </Link>

      <article className="referral-hero">
        <img className="referral-hero__bg" src={homeAssets.referral} alt="" />
        <div className="referral-hero__veil" />
        <div className="referral-hero__body">
          <h1 className="referral-hero__title">{t(language, "referralTitle")}</h1>
          <p className="referral-hero__sub">{t(language, "referralBody")}</p>
        </div>
      </article>

      <ol className="referral-steps">
        <li>
          <span className="referral-steps__n">1</span>
          <span>{t(language, "referralStep1")}</span>
        </li>
        <li>
          <span className="referral-steps__n">2</span>
          <span>{t(language, "referralStep2")}</span>
        </li>
        <li>
          <span className="referral-steps__n">3</span>
          <span>
            {language === "it" ? (
              <>
                Ricevi <strong>3 giorni in top</strong> — il tuo profilo sale tra i partecipanti
              </>
            ) : (
              <>
                Ты получаешь <strong>3 дня в топе</strong> — твоя анкета поднимается в топ участников
              </>
            )}
          </span>
        </li>
      </ol>

      {info ? (
        <div className="referral-box">
          <div className="referral-stats referral-stats--3">
            <div className="referral-stat">
              <span>{t(language, "referralInvited")}</span>
              <strong>{invited}</strong>
            </div>
            <div className="referral-stat">
              <span>{t(language, "referralWithPlus")}</span>
              <strong>{withPlus}</strong>
            </div>
            <div className="referral-stat">
              <span>{t(language, "referralTopDays")}</span>
              <strong>{topDays}</strong>
            </div>
          </div>

          <code className="referral-box__link">{info.link}</code>
          <button type="button" className="btn btn--block btn--champagne" onClick={onShare}>
            {t(language, "referralShare")}
          </button>
          <button
            type="button"
            className="btn btn--block btn--ghost referral-box__copy"
            onClick={() => void onCopy()}
          >
            {copied ? t(language, "referralCopied") : t(language, "referralCopy")}
          </button>
        </div>
      ) : (
        <p className="home-meta">{t(language, "saving")}</p>
      )}
    </section>
  );
}
