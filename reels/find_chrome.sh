# Sourced by plan.sh (and by you, before running the drawing tools by hand): sets CHROME_SHELL to the Chromium headless shell Remotion renders with (and the
# recorder's fallback browser, capture/runner.mjs).
# The cloud image's browser layout changes between Playwright builds, so try each known spot, newest layout first.
# An existing CHROME_SHELL (exported by the environment or the caller) wins if it is executable.
find_chrome_shell() {
  local c
  for c in "${CHROME_SHELL:-}" /opt/pw-browsers/chromium_headless_shell \
           /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell \
           /opt/pw-browsers/chromium_headless_shell-*/chrome-linux/headless_shell \
           /opt/pw-browsers/headless_shell_as_downloaded/chrome-headless-shell; do
    [ -n "$c" ] && [ -f "$c" ] && [ -x "$c" ] && { readlink -f "$c"; return 0; }
  done
  return 1
}
CHROME_SHELL=$(find_chrome_shell || true); export CHROME_SHELL   # exported: capture/runner.mjs falls back to it
