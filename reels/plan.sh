#!/usr/bin/env bash
# The reels of one run, a phase at a time. The scheduled Claude session writes a plan per reel in $WORK/plans/<slug>/ and calls
# these (REELS-RUNBOOK.md has the whole procedure). A reel can be in one phase while the next one is still being written.
#
#   bash reels/plan.sh prepare            first of all, in the background: checks the tools and accounts, installs, builds the demo app
#   bash reels/plan.sh validate <slug>    script, shots, sounds, scene files, recording steps: is the plan right? (seconds, no network)
#   bash reels/plan.sh record <slug>      app reels: puts the reel's content into the demo app and records it (waits for prepare)
#   bash reels/plan.sh voice <slug>       the voice, in one take. Costs credits: only a valid plan gets one, and the same script is
#                                         voiced once (`voice <slug> again` for a new take). A music reel has none: go on to check
#   bash reels/plan.sh check <slug>       puts the reel on the clock, draws a picture every half second and measures them (two minutes);
#                                         then look at $WORK/check/<slug>/sheet-*.jpg beside lines.txt
#   bash reels/plan.sh draw               in the background, after each check: draws and puts together the checked reels one after the
#                                         other (10 to 60 minutes each), also those that pass while it runs; what is drawn is kept
#   bash reels/plan.sh finish             makes what is missing, checks the files → $WORK/out/deliver/ and $WORK/out/summary.json
#   bash reels/plan.sh status             where every phase and every reel stands
#
# A plan is plan.json, compute.py (works out every number the script says → data.json), scene.ts (how each shot looks, KIT.md)
# and, for an app reel, capture.json (the recording's steps) and content/*.json (what the app "generates").
#
# Everything is in $WORK: run.log, retries.txt, status-<phase>.json, failed-<slug>.txt. Temporary failures (network, timeouts,
# rate limits, a crashed browser) get a few more tries, all noted in retries.txt and summary.json; prepare restarts once if the
# app cannot be fetched or built. A reel that fails never holds up the others. It never improvises.
#
# Env: DEMO_PASSWORD (the routine's environment has it) · the ElevenLabs key is a network secret there, or ELEVENLABS_API_KEY on
#      your own machine · WORK (default ~/reels-run, outside this repository) · MEMORA_WEB (use this clone) · MEMORA_WEB_TOKEN
#      (reads the private memora-web repo) · REEL_DATE · CAPTURE_TIMEOUT (default 1800 s a recording) · RETRY_FAST (tests)
set -Eeuo pipefail

PHASE="${1:-}"; ARG="${2:-}"; MORE="${3:-}"
case "$PHASE" in validate|voice|check|record) [ -n "$ARG" ] || { echo "usage: plan.sh $PHASE <slug>"; exit 2; };; prepare|draw|finish|status) ;;
  *) sed -n '5,18p' "$0" | cut -c3-; exit 2;; esac
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; RM="$HERE/remotion"
export WORK="${WORK:-$HOME/reels-run}"; PLANS="$WORK/plans"; mkdir -p "$PLANS"
run_py() { python3 "$HERE/plan/run.py" "$1" "$WORK" "${@:2}"; }
[ "$PHASE" != status ] || { run_py status; exit 0; }
export RUN_ATTEMPT="${RUN_ATTEMPT:-1}"; RETRY_WAIT_RUN="${RETRY_WAIT_RUN:-900}"
LOG="$WORK/run.log"; export RETRY_LOG="$WORK/retries.txt"
if [ "$PHASE" = prepare ] && [ "$RUN_ATTEMPT" = 1 ]; then : > "$LOG"; : > "$RETRY_LOG"; rm -f "$WORK"/failed-*.txt "$WORK"/status-*.json; fi
touch "$LOG" "$RETRY_LOG"; echo "### $(date -u +%H:%M:%S) plan.sh $PHASE $ARG (attempt $RUN_ATTEMPT)" >> "$LOG"
STAGE="$PHASE${ARG:+ $ARG}"; PIDS=(); PERMANENT=""; WHY=""; MW="${MEMORA_WEB:-$WORK/memora-web}"

status() { python3 - "$WORK/status-$PHASE.json" "$1" "$2" <<'EOF'
import json, os, sys, time
p, state, msg = sys.argv[1:4]; json.dump({"state": state, "message": msg, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, open(p + '.part', 'w'), indent=1); os.replace(p + '.part', p)
EOF
}
stage() { STAGE="$1"; echo "=== [$(date -u +%H:%M:%S)] $1" | tee -a "$LOG"; status running "$1"; }
note() { echo "$1" >> "$RETRY_LOG"; echo "  retry: $1" | tee -a "$LOG"; }
pause() { sleep "$( [ -n "${RETRY_FAST:-}" ] && echo 1 || echo "$1")"; }
# each server's whole process tree: npx starts next, which starts next-server
killtree() { local c; for c in $(pgrep -P "$1" 2>/dev/null || true); do killtree "$c"; done; kill "$1" 2>/dev/null || true; }
cleanup() { local p; for p in "${PIDS[@]:-}"; do [ -n "$p" ] && killtree "$p"; done
  if [ -n "${RECORDING:-}" ]; then pkill -f "[n]ext start -p 3001" 2>/dev/null || true; pkill -f "[n]ext-server" 2>/dev/null || true; pkill -f "[n]ode vproxy.cjs" 2>/dev/null || true; fi; }
fail() {
  if [ "$PHASE" = prepare ] && [ "$STAGE" = memora-web ] && [ "$RUN_ATTEMPT" = 1 ] && [ -z "$PERMANENT" ]; then
    note "prepare: '$STAGE' failed ($1), starting again in ${RETRY_WAIT_RUN} s (attempt 2 of 2)"; status running "waiting ${RETRY_WAIT_RUN} s before trying again ($1)"
    trap - EXIT ERR; pause "$RETRY_WAIT_RUN"; exec env RUN_ATTEMPT=2 MEMORA_WEB_TOKEN="${_MWT:-}" bash "$HERE/plan.sh" prepare; fi
  [ -z "$ARG" ] || printf '%s: %s\n' "$PHASE" "$(echo "$1" | tr '\n' ' ' | cut -c1-600)" > "$WORK/failed-$ARG.txt"
  status failed "$1"; echo "FAILED at '$STAGE': $1" | tee -a "$LOG"; exit 1; }
finished() { [ -z "$ARG" ] || rm -f "$WORK/failed-$ARG.txt"; STAGE=done; status done "$1"; echo "$1" | tee -a "$LOG"; exit 0; }
# only the main shell reports: with errtrace a failing command inside $(…) would otherwise mark a healthy run failed
trap '[ "$BASH_SUBSHELL" = 0 ] && { status failed "a command failed (line $LINENO): see run.log"; echo "FAILED at $STAGE (line $LINENO)" | tee -a "$LOG"; }' ERR
trap cleanup EXIT
# retry <tries> <pause_s> <label> <command…>: for temporary failures. A command that returns 2 says "no use trying again".
ATTEMPT=1
retry() { local n=$1 p=$2 label=$3 i rc; shift 3
  for ((i = 1; i <= n; i++)); do ATTEMPT=$i
    if "$@"; then [ "$i" -gt 1 ] && note "$label: worked on attempt $i of $n"; return 0; else rc=$?; fi
    [ "$rc" = 2 ] && { PERMANENT=1; return 1; }
    if [ "$i" -lt "$n" ]; then echo "  $label failed (attempt $i of $n), again in $p s${WHY:+: $WHY}" | tee -a "$LOG"; pause "$p"; fi
  done; note "$label: failed $n times${WHY:+: $WHY}"; return 1; }
# tool <seconds> <command…>: runs it in the Remotion folder, its output goes to the log; WHY holds its last words
tool() { local t=$1 o rc=0; shift; o=$(mktemp); (cd "$RM" && timeout "$t" "$@") >"$o" 2>&1 || rc=$?; cat "$o" >>"$LOG"; WHY=""
  [ "$rc" = 0 ] || { WHY=$(grep -vE '^\s+at |^\s*$' "$o" | tail -3 | tr '\n' ' ' | cut -c1-400); [ "$rc" != 124 ] || WHY="took longer than $t s"; }; rm -f "$o"; return $rc; }
AUTH_ERR='Authentication failed|could not read Username|returned error: 40[13]|Invalid login credentials|invalid_grant'
cfg() { python3 -c "import json; c = json.load(open('$HERE/config.json')); print($1)"; }
slugs() { local d; for d in "$PLANS"/*/; do [ -f "$d/plan.json" ] && basename "$d"; done | sort; return 0; }
kind() { python3 -c "import json, sys; print(json.load(open(sys.argv[1])).get('kind'))" "$PLANS/$1/plan.json"; }
source "$HERE/find_chrome.sh"   # sets CHROME_SHELL

# numpy and Pillow, for the python3 this script uses. The test imports what the checks import: a Pillow built for another Python
# imports as a package and fails on Image. --ignore-installed puts a working copy in front of a broken system one.
py_ok() { python3 -c "import numpy; from PIL import Image, ImageDraw, ImageFont" >/dev/null 2>&1; }
py_deps() { py_ok && return 0; echo "  numpy or Pillow is missing or broken for $(python3 --version 2>&1): installing" | tee -a "$LOG"
  python3 -m pip install -q --break-system-packages --ignore-installed numpy Pillow >>"$LOG" 2>&1 || python3 -m pip install -q --user --ignore-installed numpy Pillow >>"$LOG" 2>&1; py_ok; }
npm_ci() { (cd "$1" && npm ci --no-audit --no-fund >>"$LOG" 2>&1); }
# prepare and a check may both get here first: one installs, the other waits (npm writes .package-lock.json last)
remotion_ready() { ( flock 8; [ -f "$RM/node_modules/.package-lock.json" ] || retry 3 20 "npm ci (remotion)" npm_ci "$RM" ) 8>"$WORK/npm.lock"; }

# One real, tiny speech request before anything else, with the same client as tts.mjs. If it fails, curl tries the same, so the
# log shows whether it is the key and account (both fail) or how Node reaches the network. Only codes are printed, never a key.
eleven_check() { local out rc=0 hdr=() cc tmp
  out=$(cd "$HERE/voice" && node check.mjs 2>&1) || rc=$?; echo "$out" | tee -a "$LOG"; [ "$rc" = 0 ] && return 0
  tmp=$(mktemp); [ -n "${ELEVENLABS_API_KEY:-}" ] && hdr=(-H "xi-api-key: ${ELEVENLABS_API_KEY}")
  cc=$(curl -s -o "$tmp" -w '%{http_code}' --max-time 30 "${hdr[@]}" -H 'content-type: application/json' -d '{"text":"Hi.","model_id":"'"$(cfg "c['voice_model']")"'"}' \
       "https://api.elevenlabs.io/v1/text-to-speech/$(cfg "c['voices'][0]['id']")?output_format=mp3_22050_32" 2>/dev/null) || cc=000
  echo "elevenlabs check (curl, same request): HTTP $cc $(head -c 300 "$tmp" | tr -d '\n' | grep -o '"status":"[^"]*"' || true)" | tee -a "$LOG"; rm -f "$tmp"
  [ "$rc" = 1 ] && { echo "  (the network, not the account: the voice step tries again by itself)" | tee -a "$LOG"; return 0; }
  PERMANENT=1; fail "ElevenLabs refused the voice request: $(echo "$out" | head -1 | sed 's/^elevenlabs check: //')"; }

# ── validate: everything that can be known before a credit or a minute is spent ─────────────────────────────────────
validate_plan() { local s=$1 d="$PLANS/$1"
  [ -f "$d/plan.json" ] || { echo "there is no plan at $d/plan.json"; return 1; }
  [ -f "$d/compute.py" ] || { echo "compute.py is missing: it works out every number the script says and writes data.json"; return 1; }
  (cd "$d" && python3 compute.py) || { echo "compute.py failed: a number or a claim does not hold"; return 1; }
  python3 "$HERE/plan/validate_plan.py" "$d" "$HERE/config.json" || return 1
  python3 "$RM/tools/lint_scene.py" "$d" || return 1
  if [ "$(kind "$s")" = app ]; then python3 "$HERE/plan/validate_content.py" "$d" && python3 "$HERE/plan/validate_capture.py" "$d" || return 1; fi
  if [ -f "$WORK/assignment.json" ]; then python3 "$HERE/plan/history.py" check-plan "$d" "$WORK/assignment.json" || return 1; fi; }   # today's topics, and nothing made before
valid() { local o; o=$(validate_plan "$1" 2>&1) || { echo "$o" | tee -a "$LOG"; fail "the plan has mistakes: $(echo "$o" | grep -m2 -E '^\s+-' | sed 's/^ *- //' || true)"; }; echo "$o" >> "$LOG"; }
if [ "$PHASE" = validate ]; then stage "validate $ARG"; valid "$ARG"; finished "the plan $ARG is valid"; fi

# ── voice: one take of the whole script ─────────────────────────────────────────────────────────────────────────────
if [ "$PHASE" = voice ]; then
  stage "voice $ARG"; valid "$ARG"; [ "$(kind "$ARG")" != music ] || finished "$ARG is a music reel, it has no voice; next: plan.sh check $ARG"
  V="$WORK/voice/$ARG"; ASK="$WORK/voice/$ARG.json"; mkdir -p "$WORK/voice"
  python3 - "$PLANS/$ARG/plan.json" "$ASK" "$ARG" "$HERE/config.json" <<'EOF'
import json, sys
plan, slug, cfg = json.load(open(sys.argv[1])), sys.argv[3], json.load(open(sys.argv[4])); v = plan['vo']; voice = next(x for x in cfg['voices'] if x['name'] == v['voice'])
# eleven_v4 reads stability in steps (0 creative, 0.5 natural, 1 robust); in the creative range it can drop text
json.dump({'name': slug, 'voice_name': voice['name'], 'voice_id': voice['id'], 'models': [cfg['voice_model']], 'voice_settings': voice.get('settings', {'stability': 0.5, 'similarity_boost': 0.75}),
           'tone': v.get('tone') or (None if v['lines'][0]['text'].lstrip().startswith('[') else 'conversational'), 'lines': [{'text': l['text'].replace('*', '')} for l in v['lines']]}, open(sys.argv[2], 'w'), indent=1)      # the stars mark key words for the captions
EOF
  if [ "$MORE" != again ] && [ -f "$V/manifest.json" ] && cmp -s "$ASK" "$V/asked.json"; then finished "$ARG is voiced already with this very script (a new take: plan.sh voice $ARG again)"; fi
  rm -rf "$V"; o=$(cd "$HERE/voice" && TTS_OUT="$V" node tts.mjs "$ASK" 2>&1) || { echo "$o" >> "$LOG"; fail "no voice: $(echo "$o" | grep -E '^stopping:|→' | tail -2 | tr '\n' ' ' | sed 's/^stopping: //')"; }
  echo "$o" >> "$LOG"; cp "$ASK" "$V/asked.json"; rm -f "$WORK/check/$ARG/ok"; finished "$ARG is voiced; next: plan.sh check $ARG"
fi

# ── check: on the clock, no mistakes in the scene, pictures worth drawing ───────────────────────────────────────────
if [ "$PHASE" = check ]; then
  s="$ARG"; C="$WORK/check/$s"; D="$WORK/draw/$s"; REC=(); rm -rf "$C"; mkdir -p "$C" "$D"; stage "check $s"; py_deps || fail "numpy and Pillow could not be installed"
  bad() { printf '%s\n' "$1" > "$C/error.txt"; echo "$1" | tee -a "$LOG"; fail "$(echo "$1" | grep -m2 -E '^\s+-' | sed 's/^ *- //' || echo "$1" | head -3)"; }
  o=$(validate_plan "$s" 2>&1) || bad "$o"
  if [ "$(kind "$s")" = app ]; then REC=("$WORK/recordings/$s"); [ -f "${REC[0]}/clip.mp4" ] || bad "there is no recording yet: plan.sh record $s"; o=$(python3 "$HERE/capture/check_capture.py" "${REC[0]}" 2>&1) || bad "the recording cannot be used, record it again (plan.sh record $s): $o"; fi
  [ "$(kind "$s")" = music ] || [ -f "$WORK/voice/$s/manifest.json" ] || bad "there is no voice yet: plan.sh voice $s"
  o=$(python3 "$RM/tools/resolve_reel.py" "$PLANS/$s" "$WORK/voice/$s" "${REC[@]}" 2>&1) || bad "$(echo "$o" | tail -4)"; echo "$o" | tee -a "$LOG" > "$C/timing.txt"
  remotion_ready || bad "Remotion could not be installed"
  # types: this reel's files and the kit; what is wrong in another reel is that reel's business
  o=$(cd "$RM" && npx tsc -p . 2>&1 | grep 'error TS' | grep -E "^src/reels/$s/|^src/(scene|words)/" | head -20 || true); [ -z "$o" ] || bad "scene.ts has type errors: 
$o"
  retry 2 10 "pictures of $s" tool 900 node tools/draw.mjs "$s" "$D" look || bad "the scene cannot be drawn: $WHY"
  o=$(python3 "$RM/tools/measure.py" "$RM/src/reels/$s" "$D" 2>&1) || { echo "$o" > "$C/pictures.txt"; bad "$o"; }; echo "$o" | tee -a "$LOG" | tee "$C/pictures.txt"
  retry 2 10 "words of $s" tool 600 node tools/words.mjs "$s" "$D" look || bad "the words cannot be laid over the pictures: $WHY"
  run_py sheet "$s" | tee -a "$LOG"; touch "$C/ok"; finished "$s passed: look at $C/sheet-*.jpg beside lines.txt, then plan.sh draw (in the background)"
fi

# ── draw: every checked reel, one after the other ───────────────────────────────────────────────────────────────────
make_one() { local s=$1 p=$2 d="$WORK/draw/$1"; mkdir -p "$d"
  step() { local label=$1; shift; stage "$s: $label"; retry 2 15 "$s: $label" "$@" || { echo "draw: $label failed: $WHY" > "$WORK/failed-$s.txt"; echo "  NOT MADE $s: $label failed: $WHY" | tee -a "$LOG"; return 1; }; }
  step shots tool 7200 node tools/draw.mjs "$s" "$d" shots && step "joining the shots" tool 1200 node tools/draw.mjs "$s" "$d" join && step words tool 3600 node tools/words.mjs "$s" "$d" film \
    && step cover tool 900 node tools/draw.mjs "$s" "$d" cover && step "cover, words" tool 900 node tools/words.mjs "$s" "$d" cover \
    && step sound tool 600 python3 "$HERE/sound/sound.py" "src/reels/$s/resolved.json" "src/reels/$s/vo" "$d/sound.wav" \
    && step "picture and sound together" tool 300 ffmpeg -nostdin -y -loglevel error -i "$d/words.mp4" -i "$d/sound.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$d/reel.mp4" || return 1
  if ! o=$(run_py verify "$s" 2>&1); then echo "draw: $(echo "$o" | sed 's/^ *- //' | tr '\n' ' ')" > "$WORK/failed-$s.txt"; echo "  NOT RIGHT $s: $o" | tee -a "$LOG"; return 1; fi
  rm -f "$d/graded.mp4" "$d/words.mp4" "$d/sound.wav" "$WORK/failed-$s.txt"; echo "$p" > "$d/made.txt"; echo "  MADE $s" | tee -a "$LOG"; }
draw_all() { local s p again=1; declare -A tried=()
  while [ -n "$again" ]; do again=""
    for s in $(slugs); do [ -f "$WORK/check/$s/ok" ] || continue; p=$(run_py print "$s"); [ "$(cat "$WORK/draw/$s/made.txt" 2>/dev/null || true)" = "$p" ] && continue; [ "${tried[$s]:-}" = "$p" ] && continue
      tried[$s]=$p; again=1; make_one "$s" "$p" || true; done; done; }
if [ "$PHASE" = draw ]; then
  exec 9>"$WORK/draw.lock"; flock -n 9 || { echo "already drawing: it takes in every reel that has passed its check (plan.sh status)"; exit 0; }
  renice -n 10 $$ >/dev/null 2>&1 || true      # recordings and checks go first
  py_deps || fail "numpy and Pillow could not be installed"; remotion_ready || fail "Remotion could not be installed"; draw_all; finished "nothing left to draw"
fi

# ── finish: what is missing, then the files ─────────────────────────────────────────────────────────────────────────
if [ "$PHASE" = finish ]; then
  stage "waiting for the drawing"; exec 9>"$WORK/draw.lock"; flock 9
  py_deps || fail "numpy and Pillow could not be installed"; remotion_ready || fail "Remotion could not be installed"; draw_all; stage "checking the files"
  run_py deliver "${REEL_DATE:-$(TZ=Asia/Kolkata date +%F)}" | tee -a "$LOG" || fail "no reel came out: see $WORK/out/summary.json"
  finished "the reels are in $WORK/out/deliver"
fi

# ── record: content → reset → record → check, on the app that prepare built ─────────────────────────────────────────
servers_up() { local port ok=""
  retry 3 20 "npm ci (capture)" npm_ci "$HERE/capture" || fail "npm ci failed in capture/"; cleanup; sleep 1      # nothing left over may still hold the ports
  for port in 3000 3001; do curl -s -o /dev/null "http://localhost:$port" && fail "port $port is still in use by an earlier server"; done
  (cd "$MW" && exec npx next start -p 3001 >>"$WORK/next.log" 2>&1) & PIDS+=($!)
  (cd "$HERE/capture" && exec node vproxy.cjs >>"$WORK/vproxy.log" 2>&1) & PIDS+=($!)
  for _ in $(seq 1 120); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/auth/login || true)" = 200 ] && { ok=1; break; }; sleep 1; done
  [ -n "$ok" ] || fail "the app did not come up on :3000 within two minutes"; }
seed() { local out rc=0; out=$(mktemp); (cd "$MW" && set -a && . ./.env.local && set +a && npm run seed:demo) >"$out" 2>&1 || rc=$?; cat "$out" >> "$LOG"; ! grep -qE "$AUTH_ERR" "$out" || rc=2; rm -f "$out"; return $rc; }
# the app's "generation" reads demo-content/*.json at every request: put in this reel's content, then reset the account
install() { git -C "$MW" checkout --quiet -- demo-content && python3 "$HERE/plan/install_content.py" "$PLANS/$1" "$MW" >>"$LOG" && seed; }
capture() { [ "$ATTEMPT" = 1 ] || install "$1" || return 1; rm -rf "$WORK/recordings/$1"; mkdir -p "$WORK/recordings/$1"
  (cd "$HERE/capture" && CAPTURE_OUT="$WORK/recordings/$1" timeout "${CAPTURE_TIMEOUT:-1800}" node runner.mjs "$PLANS/$1/capture.json" >>"$LOG" 2>&1) && [ -s "$WORK/recordings/$1/clip.mp4" ]; }
if [ "$PHASE" = record ]; then
  stage "record $ARG"; valid "$ARG"; [ "$(kind "$ARG")" = app ] || fail "$ARG is a line reel: there is nothing to record"; [ -n "${DEMO_PASSWORD:-}" ] || fail "DEMO_PASSWORD is not set (the environment's variables)"
  exec 6>"$WORK/record.lock"; flock 6; RECORDING=1      # one recording at a time: there is one demo account. Only the one that records may stop the app's servers
  if [ ! -f "$WORK/app-ready" ] && [ -f "$WORK/prepare.lock" ]; then stage "record $ARG: waiting for the demo app"; flock "$WORK/prepare.lock" true; fi
  [ -f "$WORK/app-ready" ] || fail "the demo app is not built: run plan.sh prepare first (plan.sh status says why it failed)"
  MW="$(cat "$WORK/app-ready")"      # where prepare built it
  stage "record $ARG: servers"; servers_up; trap 'cleanup; git -C "$MW" checkout --quiet -- demo-content 2>/dev/null || true' EXIT
  stage "record $ARG: content"; retry 2 30 "content and reset ($ARG)" install "$ARG" || fail "$( [ -n "$PERMANENT" ] && echo 'the demo login was refused: is DEMO_PASSWORD right?' || echo 'its content could not be put into the app, or the demo account not reset (run.log)')"
  stage "record $ARG: recording"; retry 2 15 "recording $ARG" capture "$ARG" || fail "the recording failed: $(tail -3 "$LOG" | tr '\n' ' ' | cut -c1-300)"
  o=$(python3 "$HERE/capture/check_capture.py" "$WORK/recordings/$ARG" 2>&1) || { echo "$o" | tee -a "$LOG"; fail "the recording looks wrong: $o"; }; echo "$o" | tee -a "$LOG"
  rm -f "$WORK/check/$ARG/ok"; finished "$ARG is recorded; next: plan.sh voice $ARG, then check"
fi

# ── prepare: tools, accounts, installs, the demo app ────────────────────────────────────────────────────────────────
[ "$RUN_ATTEMPT" = 2 ] || exec 7>"$WORK/prepare.lock"      # the second attempt still holds it: opened again, a waiting recording would get in between
flock -n 7 || { echo "prepare is already running (plan.sh status)"; exit 0; }
rm -f "$WORK/app-ready"; stage tools
for c in node npm npx git ffmpeg ffprobe python3 curl flock; do command -v "$c" >/dev/null || fail "this machine has no $c"; done
retry 2 10 "pip install numpy Pillow" py_deps || fail "numpy and Pillow could not be installed"
[ -n "$CHROME_SHELL" ] || fail "there is no Chromium headless shell under /opt/pw-browsers (CHROME_SHELL names another one)"
HW="$(nproc 2>/dev/null || echo 1) core(s), $(lscpu 2>/dev/null | sed -n 's/^Model name:[[:space:]]*//p' | head -1), $(awk '/MemTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo 2>/dev/null) GB RAM"; echo "$HW" > "$WORK/hardware.txt"; echo "machine: $HW" | tee -a "$LOG"
APP=1; if [ -f "$WORK/assignment.json" ] && ! python3 -c "import json, sys; sys.exit(not any(r.get('kind') == 'app' for r in json.load(open(sys.argv[1]))['reels']))" "$WORK/assignment.json"; then APP=""; echo "no app reel today: the demo app is not built" | tee -a "$LOG"; fi
[ -z "$APP" ] || [ -n "${DEMO_PASSWORD:-}" ] || fail "DEMO_PASSWORD is not set (the environment's variables)"
stage "ElevenLabs"; eleven_check
stage "installing Remotion"; remotion_ready || fail "Remotion could not be installed"
[ -n "$APP" ] || finished "ready (no demo app today)"

stage memora-web
BRANCH=$(cfg "c['memora_web']['branch']")
if [ -n "${MEMORA_WEB_TOKEN:-}" ]; then        # for this stage's git calls only, never written to disk
  export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="http.https://github.com/.extraheader" GIT_CONFIG_VALUE_0="Authorization: Basic $(printf 'x-access-token:%s' "$MEMORA_WEB_TOKEN" | base64 | tr -d '\n')"; fi
mw_get() { local out rc=0; out=$(mktemp)
  if [ -d "$MW/.git" ]; then { git -C "$MW" fetch --quiet origin "$BRANCH" && git -C "$MW" checkout --quiet -B "$BRANCH" "origin/$BRANCH"; } >"$out" 2>&1 || rc=$?
  else case "$MW" in "$WORK"/*) rm -rf "$MW";; esac; git clone --quiet --depth 1 --branch "$BRANCH" "$(cfg "c['memora_web']['repo']")" "$MW" >"$out" 2>&1 || rc=$?; fi
  cat "$out" >> "$LOG"; ! grep -qE "$AUTH_ERR" "$out" || rc=2; rm -f "$out"; return $rc; }
retry 3 20 "memora-web clone" mw_get || fail "could not get memora-web ($BRANCH): $( [ -n "$PERMANENT" ] && echo 'GitHub refused the token: is MEMORA_WEB_TOKEN set, unexpired and allowed to read memora-web?' || echo 'the network, see run.log')"
_MWT="${MEMORA_WEB_TOKEN:-}"; unset GIT_CONFIG_COUNT GIT_CONFIG_KEY_0 GIT_CONFIG_VALUE_0 MEMORA_WEB_TOKEN      # kept, unexported, for the one restart
echo "memora-web at $(git -C "$MW" rev-parse --short HEAD)" | tee -a "$LOG"
grep -q '"seed:demo"' "$MW/package.json" || { PERMANENT=1; fail "memora-web's package.json has no seed:demo script: the demo branch lost it (check it after merging prod)"; }
grep -q "process.env.DEMO_PASSWORD" "$MW/scripts/seed-demo-content.ts" || { PERMANENT=1; fail "memora-web's seed script no longer reads DEMO_PASSWORD"; }
python3 - "$MW/.env.local" "$HERE/config.json" <<'EOF'
import json, sys
open(sys.argv[1], 'w').write(''.join(f'{k}="{v}"\n' for k, v in json.load(open(sys.argv[2]))['public_env'].items()))
EOF
retry 3 20 "npm ci (memora-web)" npm_ci "$MW" || fail "npm ci failed in memora-web"
(cd "$MW" && npx next build >>"$LOG" 2>&1) || fail "next build failed"
(cd "$MW" && pwd) > "$WORK/app-ready.part"; mv "$WORK/app-ready.part" "$WORK/app-ready"; finished "ready: the demo app is built"
