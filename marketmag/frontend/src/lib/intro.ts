/**
 * Remembers whether the scroll intro has played during this visit.
 *
 * Stored in sessionStorage, which survives page reloads but is cleared when the
 * app/tab is closed - so the intro plays once every time the app is opened.
 * Logging out also clears it (see AuthContext), so it plays again after logout.
 */
const STORAGE_KEY = 'marketmag:intro-seen';

/**
 * Fallback for when sessionStorage is unavailable (storage blocked). It at
 * least keeps the intro from replaying until the page is reloaded.
 */
let seenThisSession = false;

export function hasSeenIntro(): boolean {
  if (seenThisSession) return true;
  try {
    return sessionStorage.getItem(STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

export function markIntroSeen(): void {
  seenThisSession = true;
  try {
    sessionStorage.setItem(STORAGE_KEY, '1');
  } catch {
    /* nothing we can do; the in-memory flag above still holds */
  }
}

/** Used on logout and by the "Watch again" button in Settings. */
export function forgetIntro(): void {
  seenThisSession = false;
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    /* ignore */
  }
}
