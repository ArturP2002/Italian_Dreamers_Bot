import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { type Language, loadLanguage, saveLanguage } from "./i18n/messages";
import { claimLegacyInvite, claimReferral, fetchMe, patchLanguage, type MeUser } from "./lib/api";
import { BottomNav, bottomNavActive } from "./components/BottomNav";
import { initTelegramFullscreen } from "./lib/telegramViewport";
import { AdFormScreen } from "./screens/AdFormScreen";
import { AdminScreen } from "./screens/AdminScreen";
import { CatalogProfileScreen } from "./screens/CatalogProfileScreen";
import { CatalogScreen } from "./screens/CatalogScreen";
import { ChatScreen } from "./screens/ChatScreen";
import { CreditsScreen } from "./screens/CreditsScreen";
import { HomeScreen } from "./screens/HomeScreen";
import { InboxScreen } from "./screens/InboxScreen";
import { LoadingScreen } from "./screens/LoadingScreen";
import { MessageCardScreen } from "./screens/MessageCardScreen";
import { ProfileWizard } from "./screens/ProfileWizard";
import { ReferralScreen } from "./screens/ReferralScreen";
import { SupportScreen } from "./screens/SupportScreen";
import { LikesScreen } from "./screens/LikesScreen";
import { VerifyScreen } from "./screens/VerifyScreen";
import { NewcomersScreen } from "./screens/NewcomersScreen";
import { WaitingSentScreen } from "./screens/WaitingSentScreen";
import { WriteLetterScreen } from "./screens/WriteLetterScreen";

const BOOT_MIN_MS = 1200;

function readStartParam(): string | null {
  const tg = window.Telegram?.WebApp;
  const fromTg = (tg?.initDataUnsafe as { start_param?: string } | undefined)?.start_param;
  if (fromTg) return fromTg;
  const q = new URLSearchParams(window.location.search).get("startapp");
  return q;
}

function resolveLanguage(user: MeUser | null, stored: Language | null): Language {
  if (stored) return stored;
  if (user?.language_code === "it" || user?.language_code === "ru") return user.language_code;
  return "ru";
}

function AdminGate({ language, me }: { language: Language; me: MeUser | null }) {
  if (me === null) {
    return (
      <section className="screen screen--work">
        <p className="heading-display" style={{ color: "var(--color-champagne)", fontSize: 22 }}>
          Italian Dreamers
        </p>
      </section>
    );
  }
  if (!me.is_admin) {
    return <Navigate to="/" replace />;
  }
  return <AdminScreen language={language} />;
}

/** Sympathies need a completed registration: guests go to the profile wizard. */
function RequireRegistered({ me, children }: { me: MeUser | null; children: ReactNode }) {
  if (me === null) {
    return (
      <section className="screen screen--milky">
        <p className="home-meta">…</p>
      </section>
    );
  }
  if (me.is_registered === false) {
    return <Navigate to="/profile" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const initialLanguageRef = useRef(loadLanguage());
  const [language, setLanguage] = useState<Language | null>(() => initialLanguageRef.current);
  const [me, setMe] = useState<MeUser | null>(null);
  const [booting, setBooting] = useState(() => Boolean(initialLanguageRef.current));
  const [deepLinkHandled, setDeepLinkHandled] = useState(false);

  useEffect(() => initTelegramFullscreen(), []);

  const refreshMe = useCallback(async () => {
    const user = await fetchMe();
    setMe(user);
    return user;
  }, []);

  // Returning user: show poster splash while profile loads (min duration for polish).
  useEffect(() => {
    const stored = initialLanguageRef.current;
    if (!stored) return;

    let cancelled = false;
    const startedAt = Date.now();

    void (async () => {
      const user = await refreshMe();
      if (cancelled) return;

      const nextLang = resolveLanguage(user, stored);
      setLanguage(nextLang);
      saveLanguage(nextLang);

      if (user && user.language_code !== nextLang) {
        const updated = await patchLanguage(nextLang);
        if (!cancelled && updated) setMe(updated);
      }

      const wait = Math.max(0, BOOT_MIN_MS - (Date.now() - startedAt));
      if (wait > 0) await new Promise((r) => setTimeout(r, wait));
      if (!cancelled) setBooting(false);
    })();

    return () => {
      cancelled = true;
    };
  }, [refreshMe]);

  // First visit after language choice: load profile without splash.
  useEffect(() => {
    if (!language || initialLanguageRef.current) return;
    void (async () => {
      const user = await refreshMe();
      if (user && user.language_code !== language) {
        const updated = await patchLanguage(language);
        if (updated) setMe(updated);
      }
    })();
  }, [language, refreshMe]);

  useEffect(() => {
    if (!language || booting || deepLinkHandled) return;
    const param = readStartParam();
    if (!param) {
      setDeepLinkHandled(true);
      return;
    }
    void (async () => {
      if (param.startsWith("write_")) {
        const profileId = Number(param.slice("write_".length));
        if (Number.isFinite(profileId) && profileId > 0) {
          navigate(`/write/${profileId}`, { replace: true });
        }
      } else if (/^inbox_\d+$/.test(param)) {
        navigate(`/inbox/${param.slice("inbox_".length)}`, { replace: true });
      } else if (/^chat_\d+$/.test(param)) {
        navigate(`/chat/${param.slice("chat_".length)}`, { replace: true });
      } else if (param.startsWith("ref_")) {
        const code = param.slice("ref_".length);
        if (code) {
          try {
            await claimReferral(code);
          } catch {
            /* ignore invalid codes */
          }
        }
      } else if (param === "referral") {
        navigate("/referral", { replace: true });
      } else if (param === "newcomers") {
        navigate("/newcomers", { replace: true });
      } else if (param === "ads") {
        navigate("/ads", { replace: true });
      } else if (param === "admin") {
        navigate("/admin", { replace: true });
      } else if (param.startsWith("legacy_")) {
        const token = param.slice("legacy_".length);
        if (token) {
          try {
            await claimLegacyInvite(token);
          } catch {
            /* invalid or already taken */
          }
          navigate("/profile", { replace: true });
        }
      } else if (param.startsWith("catalog_")) {
        const id = Number(param.slice("catalog_".length));
        if (Number.isFinite(id) && id > 0) navigate(`/catalog/${id}`, { replace: true });
      } else if (param === "profile") {
        navigate("/profile", { replace: true });
      }
      setDeepLinkHandled(true);
    })();
  }, [language, booting, deepLinkHandled, navigate]);

  const handleEnter = (next: Language) => {
    saveLanguage(next);
    setLanguage(next);
    setBooting(false);
  };

  const handleLanguageChange = (next: Language) => {
    saveLanguage(next);
    setLanguage(next);
    void patchLanguage(next).then((updated) => {
      if (updated) setMe(updated);
    });
  };

  const needsLanguageChoice = !language;
  const showSplash = needsLanguageChoice || booting;

  if (showSplash) {
    return (
      <div className="app-shell">
        <LoadingScreen
          mode={needsLanguageChoice ? "choose" : "boot"}
          onEnter={handleEnter}
        />
      </div>
    );
  }

  return (
    <div className={`app-shell${bottomNavActive(pathname) ? " app-shell--nav" : ""}`}>
      <Routes>
        <Route
          path="/"
          element={
            <HomeScreen
              language={language}
              me={me}
              onLanguageChange={handleLanguageChange}
              onMeRefresh={() => void refreshMe()}
            />
          }
        />
        <Route path="/support" element={<SupportScreen language={language} me={me} />} />
        <Route path="/catalog" element={<CatalogScreen language={language} me={me} />} />
        <Route
          path="/catalog/:id"
          element={<CatalogProfileScreen language={language} me={me} />}
        />
        <Route
          path="/likes"
          element={
            <RequireRegistered me={me}>
              <LikesScreen language={language} me={me} />
            </RequireRegistered>
          }
        />
        <Route
          path="/verify"
          element={<VerifyScreen language={language} onRefresh={() => void refreshMe()} />}
        />
        <Route
          path="/inbox"
          element={<InboxScreen language={language} me={me} onMeRefresh={() => void refreshMe()} />}
        />
        <Route
          path="/inbox/:id"
          element={
            <MessageCardScreen language={language} onCreditsChange={() => void refreshMe()} />
          }
        />
        <Route
          path="/inbox/:id/sent"
          element={<WaitingSentScreen language={language} me={me} onMeRefresh={() => void refreshMe()} />}
        />
        <Route
          path="/write/:profileId"
          element={
            <WriteLetterScreen language={language} me={me} onCreditsChange={() => void refreshMe()} />
          }
        />
        <Route path="/chat/:id" element={<ChatScreen language={language} me={me} />} />
        <Route
          path="/credits"
          element={
            <CreditsScreen
              language={language}
              me={me}
              onCreditsChange={() => void refreshMe()}
            />
          }
        />
        <Route path="/referral" element={<ReferralScreen language={language} />} />
        <Route path="/newcomers" element={<NewcomersScreen language={language} />} />
        <Route path="/ads" element={<AdFormScreen language={language} />} />
        <Route
          path="/profile/*"
          element={
            <ProfileWizard
              language={language}
              me={me}
              onMeRefresh={async () => {
                await refreshMe();
              }}
            />
          }
        />
        <Route path="/admin/*" element={<AdminGate language={language} me={me} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <BottomNav language={language} />
    </div>
  );
}
