const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export type MeUser = {
  id: number;
  telegram_id: number;
  username: string | null;
  first_name: string | null;
  language_code: string;
  gender: string | null;
  message_credits: number;
  is_admin: boolean;
  is_blocked: boolean;
  soft_ban_until: string | null;
  is_soft_banned: boolean;
  profile_status: string | null;
  profile_id: number | null;
  profile_scheduled_at?: string | null;
  has_username?: boolean;
  bot_write_access?: boolean;
  has_unlimited?: boolean;
  unlimited_until?: string | null;
  verification_status?: string | null;
  is_top?: boolean;
  top_until?: string | null;
  travel_interest?: boolean;
  is_registered?: boolean;
  gift_credits_left?: number;
  first_message_free_used?: boolean;
  anketa_percent?: number;
  subscription_canceled?: boolean;
  unread_locked_count?: number;
  likes_locked_count?: number;
  catalog_grace_days_left?: number | null;
};

export type ProfilePhoto = {
  id: number;
  position: number;
  url: string;
};

export type Profile = {
  id: number;
  status: string;
  name: string;
  age: number;
  age_min: number;
  age_max: number;
  height_cm: number;
  has_children: boolean;
  gender: string | null;
  wants_children: string;
  marital_status: string;
  country: string;
  city: string;
  profession: string;
  hobbies: string;
  about: string;
  desired_partner: string;
  telegram_username: string | null;
  personal_data_agreement: boolean;
  cover_question_id: number | null;
  cover_answer: string | null;
  greeting_video_url?: string | null;
  moderation_feedback: string | null;
  scheduled_at?: string | null;
  paid_at?: string | null;
  published_at?: string | null;
  photos: ProfilePhoto[];
  editable: boolean;
  can_pay?: boolean;
  channel_post_url?: string | null;
};

export type AdminProfileListItem = {
  id: number;
  status: string;
  name: string;
  age: number;
  gender: string | null;
  city: string;
  country: string;
  telegram_username: string | null;
  has_username?: boolean;
  user_telegram_id: number | null;
  user_id: number;
  moderation_feedback: string | null;
  scheduled_at: string | null;
  paid_at: string | null;
  published_at: string | null;
  approved_at: string | null;
  created_at: string;
  photo_url: string | null;
};

export type AdminProfileDetail = AdminProfileListItem & {
  height_cm: number;
  has_children: boolean;
  wants_children: string;
  marital_status: string;
  profession: string;
  hobbies: string;
  about: string;
  desired_partner: string;
  age_min: number;
  age_max: number;
  cover_question_id: number | null;
  cover_answer: string | null;
  greeting_video_url?: string | null;
  photos: ProfilePhoto[];
  message_credits: number;
  is_blocked: boolean;
};

export type AdminUser = {
  id: number;
  telegram_id: number;
  username: string | null;
  first_name: string | null;
  language_code: string;
  gender: string | null;
  message_credits: number;
  is_blocked: boolean;
  profile_id: number | null;
  profile_status: string | null;
  profile_name: string | null;
  photo_url?: string | null;
};

export type AdminPayment = {
  id: number;
  user_id: number;
  product: string;
  status: string;
  stars_amount: number;
  related_profile_id: number | null;
  created_at: string;
  completed_at: string | null;
  telegram_id: number | null;
  username: string | null;
};

export type AdminStats = {
  period?: string;
  users_total: number;
  users_blocked: number;
  users_soft_banned?: number;
  profiles_new: number;
  profiles_awaiting_payment: number;
  profiles_queued: number;
  profiles_published: number;
  profiles_rejected: number;
  payments_completed: number;
  stars_earned: number;
  publish_payments: number;
  credit_payments?: number;
  ad_payments?: number;
  credits_granted?: number;
  letters_pending?: number;
  letters_rejected?: number;
  letters_unlocked?: number;
  complaints_open?: number;
  ads_pending?: number;
  ads_queued?: number;
  ads_active?: number;
  ads_expired?: number;
  funnel_submitted?: number;
  funnel_approved?: number;
  funnel_paid?: number;
  funnel_queued?: number;
  funnel_published?: number;
  letters_new?: number;
  letters_replied_period?: number;
  letters_unlocked_period?: number;
  travel_interest_total?: number;
  travel_interest_period?: number;
};

export type CatalogCard = {
  id: number;
  name: string;
  age: number;
  city: string;
  country: string;
  gender: string | null;
  photo_urls: string[];
  already_written: boolean;
  active_request_id: number | null;
  verified: boolean;
  liked?: boolean;
  matched?: boolean;
  is_top?: boolean;
  is_new?: boolean;
  status: string;
  blurred?: boolean;
};

export type CatalogPage = {
  items: CatalogCard[];
  next_cursor: string | null;
  gender: string | null;
  blurred?: boolean;
  is_registered?: boolean;
  free_remaining?: number | null;
  total_count?: number | null;
  gate_reached?: boolean;
  day_exhausted?: boolean;
  channel_url?: string | null;
};

export type CatalogStats = {
  total_count: number | null;
  new_today_count?: number;
  is_registered: boolean;
  teaser_photo_urls: string[];
};

export type ProductLimits = {
  guest_daily_views: number;
  plus_daily_views: number;
  plus_daily_likes: number;
  plus_daily_new_chats: number;
  gift_conversations: number;
  catalog_recycle_days: number;
};

export type CatalogProfile = CatalogCard & {
  height_cm: number;
  profession: string;
  hobbies: string;
  about: string;
  about_original?: string;
  desired_partner: string;
  age_min: number;
  age_max: number;
  has_children: boolean;
  wants_children: string;
  marital_status: string;
  is_mine: boolean;
  published_at: string | null;
  last_seen_at?: string | null;
  greeting_video_url?: string | null;
  user_language?: string | null;
};

export type AdminRejectPreset = { id: string; text: string };

export type AdminCreditEntry = {
  id: number;
  entry_type: string;
  delta: number;
  balance_after: number;
  note: string | null;
  created_at: string;
};

export type AdminSlotProfile = {
  id: number;
  name: string;
  age: number;
  gender: string | null;
  status: string;
  photo_url: string | null;
};

export type AdminSlot = {
  id: number;
  slot_date: string;
  slot_index: number;
  time_local: string;
  gender: string;
  profile_id: number | null;
  scheduled_at: string | null;
  profile: AdminSlotProfile | null;
};

export type AdminSlotDay = {
  date: string;
  items: AdminSlot[];
};

export type AdRequestItem = {
  id: number;
  status: string;
  title: string;
  category: string;
  body: string;
  contact: string | null;
  desired_date: string | null;
  moderation_feedback: string | null;
  paid_at: string | null;
  scheduled_at: string | null;
  activated_at: string | null;
  expires_at: string | null;
  created_at: string;
  can_pay: boolean;
};

export type AdminAd = {
  id: number;
  status: string;
  title: string;
  category: string;
  body: string;
  contact: string | null;
  desired_date: string | null;
  media_file_id: string | null;
  moderation_feedback: string | null;
  paid_at: string | null;
  scheduled_at: string | null;
  activated_at: string | null;
  expires_at: string | null;
  channel_message_id: number | null;
  created_at: string;
  user_id: number;
  user_telegram_id: number | null;
  username: string | null;
};

export type AdminComplaint = {
  id: number;
  status: string;
  reason: string;
  admin_note: string | null;
  reporter_user_id: number;
  reporter_telegram_id: number | null;
  reported_user_id: number | null;
  message_request_id: number | null;
  created_at: string;
  resolved_at: string | null;
};

export type PublicConfig = {
  prices: {
    message_credit_stars: number;
    message_pack_10_stars: number;
    message_credit_rub?: number;
    message_pack_10_rub?: number;
    message_pack_size: number;
    profile_publish_stars: number;
    profile_publish_rub?: number;
    ad_slot_stars: number;
    unlimited_sub_stars?: number;
    unlimited_sub_rub?: number;
    unlimited_sub_eur?: number;
    catalog_top_stars?: number;
    catalog_top_rub?: number;
  };
  limits: Record<string, number>;
  timezone: string;
  bot_username?: string | null;
  channel_url?: string | null;
  channel_members?: number;
};

export type CoverQuestion = { id: number; ru: string; it: string };

export type MessageRequestItem = {
  id: number;
  status: string;
  direction: "incoming" | "outgoing";
  text: string;
  text_translated: string | null;
  reply_text: string | null;
  reply_text_translated: string | null;
  sender_name: string | null;
  sender_age: number | null;
  sender_photo_url: string | null;
  sender_city?: string | null;
  profile_id: number | null;
  profile_name: string | null;
  profile_age: number | null;
  profile_photo_url: string | null;
  profile_city: string | null;
  profile_about: string | null;
  counterpart_profile_id?: number | null;
  counterpart_city?: string | null;
  counterpart_height_cm?: number | null;
  counterpart_verified?: boolean;
  common_points?: string[];
  counterpart_username: string | null;
  counterpart_telegram_link: string | null;
  profile_deleted: boolean;
  unlocked_at: string | null;
  created_at: string;
  responded_at: string | null;
  can_reply: boolean;
  can_reject: boolean;
  can_unlock: boolean;
  can_chat: boolean;
  message_credits: number;
  has_unlimited?: boolean;
  unlock_from_gift?: boolean;
  gift_credits_left?: number;
  i_shared_telegram?: boolean;
  peer_shared_telegram?: boolean;
  moved_to_telegram?: boolean;
  content_locked?: boolean;
};

export type InboxResponse = {
  items: MessageRequestItem[];
  pending_incoming: number;
  message_credits: number;
};

export type WriteTarget = {
  profile_id: number;
  name: string;
  age: number;
  city: string;
  photo_url: string | null;
  gender: string | null;
  age_min: number;
  age_max: number;
  /** Optional: shown as the green «verified» pill when the API provides it. */
  verified?: boolean;
  sender: {
    source: "profile" | "saved";
    name: string;
    age: number;
    city: string | null;
    photo_url: string | null;
  } | null;
  recipient_active?: boolean;
  anketa_percent?: number;
};

export type ChatMessageItem = {
  id: number;
  sender_user_id: number;
  text: string;
  text_translated: string | null;
  created_at: string;
  is_mine: boolean;
};

export type ChatThread = {
  request_id: number;
  status: string;
  messages: ChatMessageItem[];
  counterpart_name: string | null;
  counterpart_age?: number | null;
  counterpart_city?: string | null;
  counterpart_height_cm?: number | null;
  counterpart_verified?: boolean;
  counterpart_photo_url?: string | null;
  counterpart_profile_id?: number | null;
  counterpart_telegram_link: string | null;
  common_points?: string[];
  profile_deleted: boolean;
  can_send: boolean;
  unlock_from_gift?: boolean;
  gift_credits_left?: number;
  i_shared_telegram?: boolean;
  peer_shared_telegram?: boolean;
  peer_telegram_link?: string | null;
  can_share_telegram?: boolean;
};

export type ReferralInfo = {
  code: string;
  link: string;
  referred_by_user_id: number | null;
  invited_count: number;
  plus_invited_count?: number;
  bonus_credits: number;
  bonus_top_days?: number;
  top_days_earned?: number;
};

export type ProfileUpdatePayload = Partial<{
  name: string;
  age: number;
  age_min: number;
  age_max: number;
  height_cm: number;
  has_children: boolean;
  gender: "male" | "female";
  wants_children: "yes" | "no" | "unsure";
  marital_status: "single" | "divorced";
  country: string;
  city: string;
  profession: string;
  hobbies: string;
  about: string;
  desired_partner: string;
  telegram_username: string;
  personal_data_agreement: boolean;
  cover_question_id: number;
  cover_answer: string;
}>;

function initDataHeader(): HeadersInit {
  const tg = window.Telegram?.WebApp;
  const initData = tg?.initData;
  if (initData) {
    return { "X-Telegram-Init-Data": initData };
  }
  const devId = import.meta.env.VITE_DEV_TELEGRAM_ID;
  if (devId) {
    return { "X-Dev-Telegram-Id": String(devId) };
  }
  return {};
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T | null> {
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...initDataHeader(),
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) return null;
    if (res.status === 204) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export function mediaUrl(path: string): string {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${API_BASE}${path}`;
}

export async function fetchMe(): Promise<MeUser | null> {
  return apiFetch<MeUser>("/api/me");
}

export async function patchLanguage(language: "ru" | "it"): Promise<MeUser | null> {
  return apiFetch<MeUser>("/api/me/language", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ language_code: language }),
  });
}

export async function patchGender(gender: "male" | "female"): Promise<MeUser | null> {
  return apiFetch<MeUser>("/api/me/gender", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ gender }),
  });
}

export async function patchPlatform(platform: string): Promise<MeUser | null> {
  return apiFetch<MeUser>("/api/me/platform", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ platform }),
  });
}

export async function patchWriteAccess(granted: boolean): Promise<MeUser | null> {
  return apiFetch<MeUser>("/api/me/write-access", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ granted }),
  });
}

export async function checkUsername(): Promise<{
  ok: boolean;
  username: string | null;
  message: string;
} | null> {
  return apiFetch("/api/me/username-check", { method: "POST" });
}

let _configCache: PublicConfig | null = null;
let _configInflight: Promise<PublicConfig | null> | null = null;

/** Cached public config — avoids price/member count flashing placeholder → real values. */
export async function fetchConfig(): Promise<PublicConfig | null> {
  if (_configCache) return _configCache;
  if (!_configInflight) {
    _configInflight = apiFetch<PublicConfig>("/api/config").then((cfg) => {
      if (cfg) _configCache = cfg;
      _configInflight = null;
      return cfg;
    });
  }
  return _configInflight;
}

export async function fetchProfile(): Promise<Profile | null> {
  return apiFetch<Profile>("/api/me/profile");
}

/** Throws on error; the message carries the API detail (e.g. `contact_forbidden`). */
export async function updateProfile(payload: ProfileUpdatePayload): Promise<Profile> {
  return apiFetchJsonOrThrow<Profile>("/api/me/profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

/** Throws on error; the message carries the API detail (e.g. `contact_forbidden`). */
export async function submitProfile(): Promise<Profile> {
  return apiFetchJsonOrThrow<Profile>("/api/me/profile/submit", { method: "POST" });
}

/** Temporarily hides a published profile from catalog or restores it. */
export async function setProfileVisibility(hidden: boolean): Promise<Profile> {
  return apiFetchJsonOrThrow<Profile>("/api/me/profile/visibility", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ hidden }),
  });
}

export type DeleteProfilePayload = {
  reason_code?: string;
  comment?: string;
};

/** Deletes the current user's profile (channel post + catalog if published). */
export async function deleteMyProfile(payload?: DeleteProfilePayload): Promise<void> {
  await apiFetchJsonOrThrow<{ ok: boolean }>("/api/me/profile", {
    method: "DELETE",
    ...(payload
      ? {
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      : {}),
  });
}

export async function uploadProfilePhoto(file: File): Promise<Profile> {
  const body = new FormData();
  body.append("file", file);
  return apiFetchJsonOrThrow<Profile>("/api/me/profile/photos", { method: "POST", body });
}

export async function deleteProfilePhoto(photoId: number): Promise<Profile | null> {
  return apiFetch<Profile>(`/api/me/profile/photos/${photoId}`, { method: "DELETE" });
}

export type GreetingVideoUploadResult =
  | { ok: true; profile: Profile }
  | { ok: false; reason: "too_large" | "failed" };

export function uploadGreetingVideo(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<GreetingVideoUploadResult> {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/me/profile/video`);
    xhr.setRequestHeader("Accept", "application/json");
    for (const [key, value] of Object.entries(initDataHeader() as Record<string, string>)) {
      xhr.setRequestHeader(key, value);
    }
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve({ ok: true, profile: JSON.parse(xhr.responseText) as Profile });
        } catch {
          resolve({ ok: false, reason: "failed" });
        }
        return;
      }
      resolve({ ok: false, reason: xhr.status === 413 ? "too_large" : "failed" });
    };
    xhr.onerror = () => resolve({ ok: false, reason: "failed" });
    const body = new FormData();
    body.append("file", file);
    xhr.send(body);
  });
}

export async function deleteGreetingVideo(): Promise<Profile | null> {
  return apiFetch<Profile>("/api/me/profile/video", { method: "DELETE" });
}

export async function fetchCoverQuestions(): Promise<CoverQuestion[]> {
  const data = await apiFetch<{ questions: CoverQuestion[] }>("/api/me/profile/cover-questions");
  return data?.questions ?? [];
}

export async function requestPublishInvoice(): Promise<{
  ok: boolean;
  stars?: number;
  queued?: boolean;
  already?: boolean;
  invoice_url?: string;
}> {
  return apiFetchJsonOrThrow("/api/me/profile/pay", { method: "POST" });
}

async function apiFetchJsonOrThrow<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...initDataHeader(),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function adminFetchStats(period?: string): Promise<AdminStats | null> {
  const q = period ? `?period=${encodeURIComponent(period)}` : "";
  return apiFetch<AdminStats>(`/api/admin/stats${q}`);
}

export async function fetchCatalog(params: {
  gender?: string | null;
  ageMin?: number | null;
  ageMax?: number | null;
  verified?: boolean;
  cursor?: string | null;
}): Promise<CatalogPage | null> {
  const search = new URLSearchParams();
  if (params.gender) search.set("gender", params.gender);
  if (params.ageMin != null) search.set("age_min", String(params.ageMin));
  if (params.ageMax != null) search.set("age_max", String(params.ageMax));
  if (params.verified) search.set("verified", "true");
  if (params.cursor) search.set("cursor", params.cursor);
  const q = search.toString() ? `?${search}` : "";
  return apiFetch<CatalogPage>(`/api/catalog${q}`);
}

export async function fetchCatalogStats(): Promise<CatalogStats | null> {
  return apiFetch<CatalogStats>("/api/catalog/stats");
}

export async function fetchCatalogProfile(id: number): Promise<CatalogProfile | null> {
  return apiFetch<CatalogProfile>(`/api/catalog/${id}`);
}

/** Throws with API detail (e.g. `day_exhausted`) so the profile screen can branch. */
export async function fetchCatalogProfileStrict(id: number): Promise<CatalogProfile> {
  return apiFetchJsonOrThrow<CatalogProfile>(`/api/catalog/${id}`);
}

export async function adminFetchRejectPresets(): Promise<AdminRejectPreset[]> {
  return (await apiFetch<AdminRejectPreset[]>("/api/admin/reject-presets")) ?? [];
}

export async function adminFetchCredits(userId: number): Promise<AdminCreditEntry[]> {
  return (await apiFetch<AdminCreditEntry[]>(`/api/admin/users/${userId}/credits`)) ?? [];
}

export async function adminFetchSlots(day?: string): Promise<AdminSlotDay | null> {
  const q = day ? `?day=${encodeURIComponent(day)}` : "";
  return apiFetch<AdminSlotDay>(`/api/admin/slots${q}`);
}

export async function adminAssignSlot(slotId: number, profileId: number | null): Promise<AdminSlotDay> {
  return apiFetchJsonOrThrow(`/api/admin/slots/${slotId}/assign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile_id: profileId }),
  });
}

export async function adminSwapSlots(slotId: number, otherSlotId: number): Promise<AdminSlotDay> {
  return apiFetchJsonOrThrow(`/api/admin/slots/${slotId}/swap`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ other_slot_id: otherSlotId }),
  });
}

export type AdminProfileListPage = {
  items: AdminProfileListItem[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

export async function adminFetchProfiles(
  status?: string,
  opts?: {
    limit?: number;
    offset?: number;
    gender?: string;
    ageMin?: number | null;
    ageMax?: number | null;
    hasUsername?: boolean | null;
    dateFrom?: string;
    dateTo?: string;
  },
): Promise<AdminProfileListPage> {
  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (opts?.limit != null) params.set("limit", String(opts.limit));
  if (opts?.offset != null) params.set("offset", String(opts.offset));
  if (opts?.gender) params.set("gender", opts.gender);
  if (opts?.ageMin != null) params.set("age_min", String(opts.ageMin));
  if (opts?.ageMax != null) params.set("age_max", String(opts.ageMax));
  if (opts?.hasUsername === true) params.set("has_username", "true");
  if (opts?.hasUsername === false) params.set("has_username", "false");
  if (opts?.dateFrom) params.set("date_from", opts.dateFrom);
  if (opts?.dateTo) params.set("date_to", opts.dateTo);
  const q = params.toString() ? `?${params}` : "";
  const data = await apiFetch<AdminProfileListPage | AdminProfileListItem[]>(`/api/admin/profiles${q}`);
  // Backward-compatible if an old API still returns a bare array.
  if (Array.isArray(data)) {
    return {
      items: data,
      total: data.length,
      limit: opts?.limit ?? data.length,
      offset: opts?.offset ?? 0,
      has_more: false,
    };
  }
  return (
    data ?? {
      items: [],
      total: 0,
      limit: opts?.limit ?? 0,
      offset: opts?.offset ?? 0,
      has_more: false,
    }
  );
}

export async function adminFetchProfile(id: number): Promise<AdminProfileDetail | null> {
  return apiFetch<AdminProfileDetail>(`/api/admin/profiles/${id}`);
}

export async function adminApproveProfile(id: number): Promise<AdminProfileDetail> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/approve`, { method: "POST" });
}

export async function adminRejectProfile(id: number, feedback: string): Promise<AdminProfileDetail> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ feedback }),
  });
}

export async function adminScheduleProfile(id: number, scheduledAt: string): Promise<AdminProfileDetail> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/schedule`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scheduled_at: scheduledAt }),
  });
}

export async function adminMarkPaid(id: number): Promise<AdminProfileDetail> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/mark-paid`, { method: "POST" });
}

export async function adminPublishNow(id: number): Promise<AdminProfileDetail> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/publish-now`, { method: "POST" });
}

export type AdminTakedown = {
  id: number;
  profile_id: number;
  user_id: number | null;
  telegram_id: number | null;
  telegram_username: string | null;
  name: string;
  age: number;
  gender: string | null;
  city: string;
  country: string;
  published_at: string | null;
  taken_down_at: string;
  admin_username: string | null;
  deleted_messages: number;
  failed_messages: number;
  closed_letters: number;
  open_chats: number;
  user_notified: boolean;
};

export type AdminTakedownResult = AdminTakedown & { complete: boolean };

export type AdminTakedownPage = {
  items: AdminTakedown[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

export async function adminTakeDownProfile(id: number, notifyUser: boolean): Promise<AdminTakedownResult> {
  return apiFetchJsonOrThrow(`/api/admin/profiles/${id}/takedown`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notify_user: notifyUser }),
  });
}

export async function adminFetchTakedowns(opts: { limit: number; offset: number }): Promise<AdminTakedownPage> {
  const params = new URLSearchParams({ limit: String(opts.limit), offset: String(opts.offset) });
  return apiFetchJsonOrThrow(`/api/admin/takedowns?${params.toString()}`);
}

export type AdminUserListPage = {
  items: AdminUser[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

export async function adminFetchUsers(
  q: string,
  opts?: { limit?: number; offset?: number },
): Promise<AdminUserListPage> {
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (opts?.limit != null) params.set("limit", String(opts.limit));
  if (opts?.offset != null) params.set("offset", String(opts.offset));
  const query = params.toString() ? `?${params}` : "";
  const data = await apiFetch<AdminUserListPage | AdminUser[]>(`/api/admin/users${query}`);
  if (Array.isArray(data)) {
    return {
      items: data,
      total: data.length,
      limit: opts?.limit ?? data.length,
      offset: opts?.offset ?? 0,
      has_more: false,
    };
  }
  return (
    data ?? {
      items: [],
      total: 0,
      limit: opts?.limit ?? 0,
      offset: opts?.offset ?? 0,
      has_more: false,
    }
  );
}

export async function adminBlockUser(id: number): Promise<AdminUser> {
  return apiFetchJsonOrThrow(`/api/admin/users/${id}/block`, { method: "POST" });
}

export async function adminUnblockUser(id: number): Promise<AdminUser> {
  return apiFetchJsonOrThrow(`/api/admin/users/${id}/unblock`, { method: "POST" });
}

export async function adminGrantCredits(id: number, delta: number, note?: string): Promise<AdminUser> {
  return apiFetchJsonOrThrow(`/api/admin/users/${id}/credits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ delta, note }),
  });
}

export async function adminFetchPayments(): Promise<AdminPayment[]> {
  return (await apiFetch<AdminPayment[]>("/api/admin/payments")) ?? [];
}

export async function adminFetchProductLimits(): Promise<ProductLimits | null> {
  return apiFetch<ProductLimits>("/api/admin/product-limits");
}

export async function adminSaveProductLimits(body: Partial<ProductLimits>): Promise<ProductLimits> {
  return apiFetchJsonOrThrow("/api/admin/product-limits", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function fetchInbox(): Promise<InboxResponse | null> {
  return apiFetch<InboxResponse>("/api/messages/inbox");
}

export async function fetchWriteTarget(profileId: number): Promise<WriteTarget | null> {
  return apiFetch<WriteTarget>(`/api/messages/write-target/${profileId}`);
}

export async function createLetter(payload: {
  profileId: number;
  text: string;
  senderName?: string;
  senderAge?: number;
  photo?: File | null;
  photoIsMine?: boolean;
}): Promise<MessageRequestItem> {
  const body = new FormData();
  body.append("profile_id", String(payload.profileId));
  body.append("text", payload.text);
  if (payload.senderName) body.append("sender_name", payload.senderName);
  if (payload.senderAge) body.append("sender_age", String(payload.senderAge));
  body.append("photo_is_mine", payload.photoIsMine ? "true" : "false");
  if (payload.photo) body.append("photo", payload.photo);
  return apiFetchJsonOrThrow<MessageRequestItem>("/api/messages", { method: "POST", body });
}

export async function fetchMessage(id: number): Promise<MessageRequestItem | null> {
  return apiFetch<MessageRequestItem>(`/api/messages/${id}`);
}

export async function rejectMessage(id: number): Promise<MessageRequestItem> {
  return apiFetchJsonOrThrow(`/api/messages/${id}/reject`, { method: "POST" });
}

export async function replyMessage(id: number, text: string): Promise<MessageRequestItem> {
  return apiFetchJsonOrThrow(`/api/messages/${id}/reply`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
}

export async function unlockMessage(id: number): Promise<MessageRequestItem> {
  return apiFetchJsonOrThrow(`/api/messages/${id}/unlock`, { method: "POST" });
}

/** Gives only the caller's own @username to the other side (no second consent). */
export async function shareTelegram(requestId: number): Promise<MessageRequestItem> {
  return apiFetchJsonOrThrow(`/api/messages/${requestId}/share-telegram`, { method: "POST" });
}

/** Hides the thread from the caller's inbox (soft hide, nothing is deleted). */
export async function hideMessage(requestId: number): Promise<MessageRequestItem> {
  return apiFetchJsonOrThrow(`/api/messages/${requestId}/hide`, { method: "POST" });
}

export async function buyMessageCredits(opts: {
  pack: boolean;
  messageRequestId?: number | null;
}): Promise<{ ok: boolean; stars?: number }> {
  return apiFetchJsonOrThrow("/api/messages/buy-credits", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      pack: opts.pack,
      message_request_id: opts.messageRequestId ?? null,
    }),
  });
}

export async function fetchChat(id: number): Promise<ChatThread | null> {
  return apiFetch<ChatThread>(`/api/messages/${id}/chat`);
}

export async function sendChatMessage(id: number, text: string): Promise<ChatMessageItem> {
  return apiFetchJsonOrThrow(`/api/messages/${id}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
}

export async function registerTravelInterest(): Promise<{ ok: boolean; already?: boolean }> {
  return apiFetchJsonOrThrow("/api/me/travel-interest", { method: "POST" });
}

export async function fetchReferral(): Promise<ReferralInfo | null> {
  return apiFetch<ReferralInfo>("/api/me/referral");
}

export async function claimReferral(code: string): Promise<ReferralInfo> {
  return apiFetchJsonOrThrow("/api/me/referral/claim", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
}

export async function submitAd(payload: {
  title: string;
  category: string;
  body: string;
  contact?: string;
  desired_date?: string;
}): Promise<AdRequestItem> {
  return apiFetchJsonOrThrow("/api/ads", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function fetchMyAds(): Promise<AdRequestItem[]> {
  return (await apiFetch<AdRequestItem[]>("/api/ads/mine")) ?? [];
}

export async function requestAdInvoice(adId: number): Promise<{ ok: boolean; stars?: number } | null> {
  return apiFetch(`/api/ads/${adId}/pay`, { method: "POST" });
}

export async function fileComplaint(payload: {
  reason: string;
  message_request_id?: number;
  reported_user_id?: number;
}): Promise<{ ok: boolean; id: number }> {
  return apiFetchJsonOrThrow("/api/complaints", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function adminFetchAds(status?: string): Promise<AdminAd[]> {
  const q = status ? `?status=${encodeURIComponent(status)}` : "";
  return (await apiFetch<AdminAd[]>(`/api/admin/ads${q}`)) ?? [];
}

export async function adminFetchAd(id: number): Promise<AdminAd | null> {
  return apiFetch<AdminAd>(`/api/admin/ads/${id}`);
}

export async function adminApproveAd(id: number): Promise<AdminAd> {
  return apiFetchJsonOrThrow(`/api/admin/ads/${id}/approve`, { method: "POST" });
}

export async function adminRejectAd(id: number, feedback: string): Promise<AdminAd> {
  return apiFetchJsonOrThrow(`/api/admin/ads/${id}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ feedback }),
  });
}

export async function adminMarkAdPaid(id: number): Promise<AdminAd> {
  return apiFetchJsonOrThrow(`/api/admin/ads/${id}/mark-paid`, { method: "POST" });
}

export async function adminActivateAdNow(id: number): Promise<AdminAd> {
  return apiFetchJsonOrThrow(`/api/admin/ads/${id}/activate-now`, { method: "POST" });
}

export async function adminFetchComplaints(status = "open"): Promise<AdminComplaint[]> {
  const q = `?status=${encodeURIComponent(status)}`;
  return (await apiFetch<AdminComplaint[]>(`/api/admin/complaints${q}`)) ?? [];
}

export async function adminResolveComplaint(
  id: number,
  status: "reviewed" | "resolved" | "dismissed",
  adminNote?: string,
): Promise<AdminComplaint> {
  return apiFetchJsonOrThrow(`/api/admin/complaints/${id}/resolve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, admin_note: adminNote }),
  });
}

export async function toggleCatalogLike(profileId: number): Promise<{ liked: boolean; matched: boolean }> {
  return apiFetchJsonOrThrow(`/api/catalog/${profileId}/like`, { method: "POST" });
}

export async function fetchLikes(kind: "sent" | "received"): Promise<{ items: CatalogCard[] }> {
  return (await apiFetch<{ items: CatalogCard[] }>(`/api/likes?kind=${kind}`)) ?? { items: [] };
}

export async function fetchNewcomers(): Promise<{ items: CatalogCard[] }> {
  return (await apiFetch<{ items: CatalogCard[] }>("/api/catalog/newcomers")) ?? { items: [] };
}

export async function buyUnlimited(): Promise<{
  ok: boolean;
  already?: boolean;
  stars?: number;
  invoice_url?: string;
}> {
  return apiFetchJsonOrThrow("/api/me/unlimited", { method: "POST" });
}

export async function cancelUnlimited(): Promise<{ ok: boolean; expires_at?: string }> {
  return apiFetchJsonOrThrow("/api/me/unlimited/cancel", { method: "POST" });
}

export async function buyCatalogTop(): Promise<{
  ok: boolean;
  already?: boolean;
  included?: boolean;
  stars?: number;
  invoice_url?: string;
}> {
  return apiFetchJsonOrThrow("/api/me/catalog-top", { method: "POST" });
}

export async function uploadVerificationSelfie(
  file: File,
): Promise<{
  ok: boolean;
  verification_status: string;
  auto_decision?: string | null;
  auto_score?: number | null;
  auto_reason?: string | null;
}> {
  const body = new FormData();
  body.append("file", file);
  return apiFetchJsonOrThrow("/api/me/verification", { method: "POST", body });
}

export async function claimLegacyInvite(token: string): Promise<{ ok: boolean; id: number; name: string }> {
  return apiFetchJsonOrThrow(`/api/me/legacy/${encodeURIComponent(token)}`, { method: "POST" });
}

export type AdminVerification = {
  id: number;
  name: string;
  age: number;
  city: string;
  status: string;
  verification_status: string;
  photo_url: string | null;
  user_telegram_id: number | null;
  username: string | null;
  auto_decision?: string | null;
  auto_score?: number | null;
  auto_reason?: string | null;
  profile_photo_urls?: string[];
};

export type AdminLegacy = {
  id: number;
  name: string;
  gender: string | null;
  city: string | null;
  age: number | null;
  channel_message_id: number | null;
  telegram_username: string | null;
  notes: string | null;
  status: string;
  invite_token: string | null;
  invited_at: string | null;
  activated_user_id: number | null;
  created_at: string;
};

export type AdminComment = {
  id: number;
  telegram_user_id: number;
  username: string | null;
  text: string;
  decision: string;
  reason: string | null;
  created_at: string;
};

export type AdminWeeklyReport = {
  id: number;
  period_start: string;
  period_end: string;
  payload: Record<string, number>;
  sent_at: string | null;
};

export async function adminFetchVerifications(): Promise<AdminVerification[]> {
  return (await apiFetch<AdminVerification[]>("/api/admin/verifications")) ?? [];
}

export async function adminDecideVerification(
  id: number,
  approved: boolean,
  feedback?: string,
): Promise<AdminVerification> {
  return apiFetchJsonOrThrow(`/api/admin/verifications/${id}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approved, feedback }),
  });
}

export async function adminFetchLegacy(status?: string): Promise<AdminLegacy[]> {
  const q = status ? `?status=${encodeURIComponent(status)}` : "";
  return (await apiFetch<AdminLegacy[]>(`/api/admin/legacy${q}`)) ?? [];
}

export async function adminCreateLegacy(body: {
  name: string;
  gender?: string;
  city?: string;
  age?: number | null;
  telegram_username?: string;
  notes?: string;
}): Promise<AdminLegacy> {
  return apiFetchJsonOrThrow("/api/admin/legacy", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function adminInviteLegacy(id: number): Promise<AdminLegacy> {
  return apiFetchJsonOrThrow(`/api/admin/legacy/${id}/invite`, { method: "POST" });
}

export async function adminSkipLegacy(id: number): Promise<AdminLegacy> {
  return apiFetchJsonOrThrow(`/api/admin/legacy/${id}/skip`, { method: "POST" });
}

export async function adminFetchComments(decision = "delete"): Promise<AdminComment[]> {
  return (await apiFetch<AdminComment[]>(`/api/admin/comments?decision=${encodeURIComponent(decision)}`)) ?? [];
}

export async function adminMarkCommentFp(id: number): Promise<AdminComment> {
  return apiFetchJsonOrThrow(`/api/admin/comments/${id}/false-positive`, { method: "POST" });
}

export async function adminFetchReports(): Promise<AdminWeeklyReport[]> {
  return (await apiFetch<AdminWeeklyReport[]>("/api/admin/reports")) ?? [];
}
