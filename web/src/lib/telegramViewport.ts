/** Enter expanded (non-fullscreen) Telegram Mini App viewport with dark native header. */

type TgViewport = {
  ready: () => void;
  expand: () => void;
  exitFullscreen?: () => void;
  disableVerticalSwipes?: () => void;
  isFullscreen?: boolean;
  setHeaderColor?: (color: string) => void;
  setBackgroundColor?: (color: string) => void;
  setBottomBarColor?: (color: string) => void;
  onEvent?: (event: string, handler: (...args: unknown[]) => void) => void;
  offEvent?: (event: string, handler: (...args: unknown[]) => void) => void;
};

const HEADER = "#1A1511";
const BG = "#1A1511";

function syncSafeAreaCssVars() {
  const root = document.documentElement;
  // Standard (non-fullscreen) mode: Telegram renders its own header bar above the webview.
  root.style.setProperty("--safe-top", "0px");
  const bottom = getComputedStyle(root).getPropertyValue("--tg-content-safe-area-inset-bottom").trim();
  const safeBottom = getComputedStyle(root).getPropertyValue("--tg-safe-area-inset-bottom").trim();
  if (bottom || safeBottom) {
    root.style.setProperty(
      "--safe-bottom",
      `calc(${safeBottom || "0px"} + ${bottom || "0px"})`,
    );
  }
}

export function initTelegramFullscreen(): () => void {
  const tg = window.Telegram?.WebApp as TgViewport | undefined;
  if (!tg) return () => undefined;

  tg.ready();
  tg.expand();
  tg.setHeaderColor?.(HEADER);
  tg.setBackgroundColor?.(BG);
  tg.setBottomBarColor?.(BG);
  tg.disableVerticalSwipes?.();

  if (tg.isFullscreen && typeof tg.exitFullscreen === "function") {
    try {
      tg.exitFullscreen();
    } catch {
      /* ignore */
    }
  }

  syncSafeAreaCssVars();

  const onSafeArea = () => syncSafeAreaCssVars();

  tg.onEvent?.("safeAreaChanged", onSafeArea);
  tg.onEvent?.("contentSafeAreaChanged", onSafeArea);
  tg.onEvent?.("viewportChanged", onSafeArea);

  return () => {
    tg.offEvent?.("safeAreaChanged", onSafeArea);
    tg.offEvent?.("contentSafeAreaChanged", onSafeArea);
    tg.offEvent?.("viewportChanged", onSafeArea);
  };
}
