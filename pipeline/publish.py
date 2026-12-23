#!/usr/bin/env python3
"""
Stage 8 -- Publish to the queue. Prepares SQL; does NOT execute it.

This is deliberate, not a limitation to work around: MCP tool access (the execute_sql call that actually talks to Supabase) belongs to the orchestrating Claude session, not to a plain Python subprocess -- the same reason history.py doesn't query Supabase directly either. What this script does is the part that's genuinely mechanical: building the exact SQL text, so the orchestrator never hand-assembles a query.

Why SQL at all for a file upload: see README.md's "getting a rendered image into Supabase Storage" section. The cloud sandbox's shell cannot reach Supabase Storage directly (egress is blocked), so uploads go through the `upload-asset` Edge Function via pg_net's net.http_post, itself triggered through execute_sql -- which IS proxied outside the sandbox's blocked egress.

Two things were tried and abandoned before landing on the design below -- recorded here so nobody re-discovers them the hard way:

  The GitHub relay (2026-09-04/05): a real post's rendered image was pushed to drafts/<format>/<slug>/NN.ext in this repo, and a github-upload-sql command built the net.http_post call pointing the Edge Function at that file's raw.githubusercontent.com URL. It worked end-to-end on a real post, but needed a dedicated SSH deploy key, a macOS launchd job polling for pending commits, and a repo-scoped read token on the Edge Function -- a lot of standing infrastructure just to avoid retyping base64. Torn down 2026-09-05.

  Make.com as the relay (2026-09-05, same day): the plan that replaced the GitHub relay was to have Make.com's webhook receive the rendered bytes directly and call the Edge Function itself. It was never built -- reachability testing that same day found that NO Claude-driven shell (this cloud sandbox, or a Mac linked via the device bridge) can reach Make's webhook host, or any third-party host, at all: outbound network from any Claude-controlled shell is restricted to a small allowlist (package registries, Anthropic's own API hosts, private IP ranges) that doesn't include Make, Supabase's own REST endpoint, or anything else third-party. Google Drive and Dropbox connectors were checked too, as a possible "upload here, hand Make the URL" step -- both would still require the image's base64 as an inline tool-call argument (neither has a local-file-path upload option), so neither reduces the cost this was meant to avoid, and Dropbox can't even take binary content or produce a public link at all. NONE of this affects Make.com's other, separate job of actually posting a queued draft to Instagram later -- that's Make reading a public Supabase Storage URL with its own outbound connection, the opposite direction from what was tested and blocked here.

Where that leaves this script (settled 2026-09-05): there is no relay. The orchestrating Claude session pays the token cost directly, via `chunk-upload` below, delegated to a cheap subagent (Haiku) specifically so that cost lands at Haiku's per-token rate and stays out of the main run's own context window -- not because there's a way to avoid generating the base64 as tool-call text. There isn't, with today's tools.

THREE upload-related commands live here:

  chunk-upload: the real path for every actual post. Splits the image's base64 into small chunks, writes one `insert` statement per chunk (so no single execute_sql call carries more than --chunk-size characters), then a trigger statement whose body is assembled *inside Postgres* via string_agg over those chunk rows -- so the trigger call itself stays small no matter how big the image is. The chunk inserts are where the real token cost lives; nothing here reduces that, it only keeps any single call small and keeps the assembly verifiably correct (see 02_verify.sql's hash check) rather than silently truncated.

  upload-sql: net.http_post with the image's raw base64 inlined directly as data_base64, no chunking. Only for genuinely tiny fixtures (a test image a few hundred bytes) or manual debugging -- never for a real rendered post, which chunk-upload exists for specifically.

  insert-sql: queues the actual outreach_drafts row once every image for a post is confirmed uploaded AND independently verified (200 OK + "ok":true, AND the storage object's byte size re-queried and compared -- see RUNBOOK.md Stage 9). Refuses an image or a deck whose content.json has no "alt_text" (a list, one text per image).

Credentials: chunk-upload and upload-sql need only --supabase-url (or a SUPABASE_URL env var) to build the target URL -- no key is threaded through this script's arguments or environment at all (updated 2026-09-11, once the legacy anon/service_role JWT keys were disabled). The secret key the generated SQL needs to authorize calling the upload-asset Edge Function lives in Supabase Vault and is looked up by name *inside* the generated SQL itself (see _net_http_post_sql's comment below) -- it never appears in this script, in a chunk/trigger .sql file on disk, or in a tool call. This is Supabase's own recommended pattern for a pg_net call using the new key system ("Migrating to publishable and secret API keys" > Database Webhooks and pg_net). One-time setup, run once in the SQL editor:
  select vault.create_secret('sb_secret_...', 'outreach_upload_secret_key');
insert-sql never needed a key either -- it only ever builds a plain INSERT.

Usage, a real post (chunk-upload, one call per image, in slide order):

  python3 publish.py chunk-upload \\
    --supabase-url "$SUPABASE_URL" \\
    --format single_image --slug my-post-slug --index 1 \\
    --image output/stat-hero/my-post-slug.jpg --out-dir /tmp/upload-01

  Writes 00_create_table.sql, 01_chunk_0000.sql...01_chunk_NNNN.sql, 02_verify.sql, 03_trigger.sql, 04_cleanup.sql, and manifest.json into --out-dir, and prints the manifest. Run each file's SQL via execute_sql IN ORDER (00, every 01_chunk in order, 02, then check 02's hash_matches is true before running 03). Run 04_cleanup.sql once 03's response is confirmed 200/ok, win or lose -- don't leave chunk rows behind.

  Then, once every image for the post is confirmed uploaded and verified (RUNBOOK.md Stage 9):

  python3 publish.py insert-sql \\
    --format single_image --feature agent --layout flow-outline \\
    --archetype feature-highlight \\
    --content content.json --asset-urls url1 [url2 ...] \\
    --notes "optional Stage 3/7 flags"

  Prints plain SQL (not JSON): one guarded INSERT that the orchestrator runs exactly as printed via execute_sql to queue the draft. It returns the new row only if every value reached the database unchanged (an md5 guard per column); no row back means nothing was inserted. format/feature/archetype/layout/topic map straight onto the outreach_drafts columns -- format must be exactly one of single_image / slideshow / reel (the table's CHECK constraint; note the underscore, not a hyphen), and format + feature are NOT NULL on the real table (confirmed 2026-09-04's capability test).
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_check import problems as deck_problems  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reels", "plan"))
from voice_lint import alt_problems  # noqa: E402

DEFAULT_BUCKET = "outreach-assets"
DEFAULT_CHUNK_SIZE = 10000


def sql_string(value) -> str:
    """A Postgres single-quoted string literal, or NULL for None."""
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def sql_text_array(values) -> str:
    if not values:
        return "ARRAY[]::text[]"
    return "ARRAY[" + ", ".join(sql_string(v) for v in values) + "]::text[]"


def sql_jsonb(obj) -> str:
    if obj is None:
        return "NULL"
    return sql_string(json.dumps(obj)) + "::jsonb"


def md5_hex(value) -> str:
    """md5 of a value's UTF-8 text, '' for None -- the same thing Postgres's md5(coalesce(x, '')) computes."""
    return hashlib.md5(("" if value is None else str(value)).encode("utf-8")).hexdigest()


def sql_ascii(value) -> str:
    """A string as a Postgres expression made only of printable ASCII, with no backslashes: every other character
    (emoji, "·", non-breaking spaces, newlines, backslashes) is written as chr(<code point>) and concatenated.

    Why: this SQL reaches the database as text the orchestrator copies into an execute_sql tool call, and that trip is lossy
    in two confirmed ways (2026-10-14): JSON-style \\uXXXX escapes get decoded into the characters they stand for, and
    invisible characters (non-breaking spaces, emoji variation selectors, zero-width joiners) get dropped or turned into
    ordinary spaces when the text is retyped. Plain ASCII with no backslashes survives both exactly, so the md5 guard in
    guarded_insert() passes whenever the SQL was copied faithfully. NULL for None.
    """
    if value is None:
        return "NULL"
    parts, run = [], []
    for ch in str(value):
        if " " <= ch <= "~" and ch != "\\":
            run.append("''" if ch == "'" else ch)
        else:
            if run:
                parts.append("'" + "".join(run) + "'")
                run = []
            parts.append(f"chr({ord(ch)})")
    if run or not parts:
        parts.append("'" + "".join(run) + "'")
    return parts[0] if len(parts) == 1 else "(" + " || ".join(parts) + ")"


def guarded_insert(table: str, text_cols: dict, casts: dict, returning: str) -> str:
    """An INSERT that only goes through if every value reached the database exactly as written here.

    The orchestrator copies this SQL into execute_sql by hand. Values are written with sql_ascii() so the SQL is plain ASCII
    that copies exactly; if anything still changes on the way, the md5 guard doesn't match and NOTHING is
    inserted: the statement returns no row instead of quietly queueing altered text. text_cols maps column -> text value
    (None allowed); casts maps column -> SQL type to cast the text to (jsonb, text[]) at insert time.
    """
    names = list(text_cols)
    values = ", ".join(sql_ascii(text_cols[c]) for c in names)
    guard = "\n  and ".join(f"md5(coalesce(v.{c}, '')) = '{md5_hex(text_cols[c])}'" for c in names)
    selected = ", ".join(f"v.{c}::{casts[c]}" if c in casts else f"v.{c}" for c in names)
    return (f"with v ({', '.join(names)}) as (\n  values ({values})\n)\n"
            f"insert into {table} ({', '.join(names)})\nselect {selected}\nfrom v\nwhere {guard}\nreturning {returning};")


def pg_text_array(values) -> str | None:
    """A text[] value written as a Postgres array literal ('{"a","b"}'), so it can travel as one guarded text value."""
    if not values:
        return "{}"
    return "{" + ",".join('"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"' for v in values) + "}"


def _resolve_supabase_url(args):
    supabase_url = args.supabase_url or os.environ.get("SUPABASE_URL")
    if not supabase_url:
        print(
            "Need --supabase-url or a SUPABASE_URL env var.",
            file=sys.stderr,
        )
        sys.exit(1)
    return supabase_url


def _image_meta(image_path, format_, slug, index):
    ext = os.path.splitext(image_path)[1].lstrip(".").lower() or "jpg"
    content_type = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    filename = f"{index:02d}.{ext}"
    storage_path = f"{format_}/{slug}/{filename}"
    return ext, content_type, storage_path


# The apikey value is looked up from Supabase Vault *inside* the generated SQL (never interpolated here) -- keeps the secret key out of this script, out of the chunk/trigger .sql files on disk, and out of any tool call. One-time setup: select vault.create_secret('sb_secret_...', 'outreach_upload_secret_key');
_VAULT_APIKEY_EXPR = (
    "(select decrypted_secret from vault.decrypted_secrets "
    "where name = 'outreach_upload_secret_key')"
)


def _net_http_post_sql(supabase_url, body):
    # Content-Type is a literal; apikey is a raw SQL expression (a vault lookup), so headers can't be one json.dumps()'d dict the way body is.
    return (
        "select net.http_post(\n"
        f"  url := {sql_string(f'{supabase_url.rstrip(chr(47))}/functions/v1/upload-asset')},\n"
        "  headers := jsonb_build_object(\n"
        "    'Content-Type', 'application/json',\n"
        f"    'apikey', {_VAULT_APIKEY_EXPR}\n"
        "  ),\n"
        f"  body := {sql_string(json.dumps(body))}::jsonb,\n"
        "  timeout_milliseconds := 15000\n"
        ") as request_id;"
    )


def cmd_upload_sql(args):
    supabase_url = _resolve_supabase_url(args)

    with open(args.image, "rb") as f:
        image_bytes = f.read()
    b64 = base64.b64encode(image_bytes).decode()

    _, content_type, storage_path = _image_meta(args.image, args.format, args.slug, args.index)
    public_url = f"{supabase_url.rstrip('/')}/storage/v1/object/public/{args.bucket}/{storage_path}"

    body = {
        "bucket": args.bucket,
        "path": storage_path,
        "contentType": content_type,
        "data_base64": b64,
    }
    sql = _net_http_post_sql(supabase_url, body)

    print(json.dumps({"path": storage_path, "public_url": public_url, "bytes": len(image_bytes), "sql": sql}, indent=2))


def cmd_chunk_upload(args):
    supabase_url = _resolve_supabase_url(args)

    with open(args.image, "rb") as f:
        image_bytes = f.read()
    b64 = base64.b64encode(image_bytes).decode()
    expected_sha256 = hashlib.sha256(b64.encode()).hexdigest()

    _, content_type, storage_path = _image_meta(args.image, args.format, args.slug, args.index)
    public_url = f"{supabase_url.rstrip('/')}/storage/v1/object/public/{args.bucket}/{storage_path}"

    upload_id = f"{args.slug}-{args.index:02d}-{int(time.time())}"
    chunks = [b64[i : i + args.chunk_size] for i in range(0, len(b64), args.chunk_size)]

    os.makedirs(args.out_dir, exist_ok=True)

    with open(os.path.join(args.out_dir, "00_create_table.sql"), "w") as f:
        f.write(
            "create table if not exists _pipeline_upload_chunks (\n"
            "  upload_id text not null,\n"
            "  idx int not null,\n"
            "  chunk text not null,\n"
            "  primary key (upload_id, idx)\n"
            ");"
        )

    for i, chunk in enumerate(chunks):
        with open(os.path.join(args.out_dir, f"01_chunk_{i:04d}.sql"), "w") as f:
            f.write(
                "insert into _pipeline_upload_chunks (upload_id, idx, chunk) values "
                f"({sql_string(upload_id)}, {i}, {sql_string(chunk)});"
            )

    with open(os.path.join(args.out_dir, "02_verify.sql"), "w") as f:
        f.write(
            "select\n"
            f"  (encode(digest(assembled, 'sha256'), 'hex') = {sql_string(expected_sha256)}) as hash_matches,\n"
            "  encode(digest(assembled, 'sha256'), 'hex') as actual_hash,\n"
            "  length(assembled) as assembled_length\n"
            "from (\n"
            "  select string_agg(chunk, '' order by idx) as assembled\n"
            f"  from _pipeline_upload_chunks where upload_id = {sql_string(upload_id)}\n"
            ") s;"
        )

    body_no_data = {
        "bucket": args.bucket,
        "path": storage_path,
        "contentType": content_type,
    }
    # body is built server-side via jsonb concatenation so the assembled base64 (verified in 02_verify.sql, above) never has to be re-embedded as a literal here -- this call stays small no matter how big the image is. The apikey header is a Vault lookup for the same reason _net_http_post_sql's is -- see that function's comment.
    with open(os.path.join(args.out_dir, "03_trigger.sql"), "w") as f:
        f.write(
            "select net.http_post(\n"
            f"  url := {sql_string(f'{supabase_url.rstrip(chr(47))}/functions/v1/upload-asset')},\n"
            "  headers := jsonb_build_object(\n"
            "    'Content-Type', 'application/json',\n"
            f"    'apikey', {_VAULT_APIKEY_EXPR}\n"
            "  ),\n"
            f"  body := ({sql_string(json.dumps(body_no_data))}::jsonb) || jsonb_build_object(\n"
            "    'data_base64',\n"
            "    (select string_agg(chunk, '' order by idx) from _pipeline_upload_chunks\n"
            f"     where upload_id = {sql_string(upload_id)})\n"
            "  ),\n"
            "  timeout_milliseconds := 20000\n"
            ") as request_id;"
        )

    with open(os.path.join(args.out_dir, "04_cleanup.sql"), "w") as f:
        f.write(f"delete from _pipeline_upload_chunks where upload_id = {sql_string(upload_id)};")

    manifest = {
        "upload_id": upload_id,
        "num_chunks": len(chunks),
        "chunk_size": args.chunk_size,
        "expected_sha256": expected_sha256,
        "path": storage_path,
        "public_url": public_url,
        "bytes": len(image_bytes),
    }
    with open(os.path.join(args.out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(json.dumps(manifest, indent=2))


def cmd_render_request_sql(args):
    with open(args.content) as f:
        content = json.load(f)
    if args.kind == "slideshow":
        found = deck_problems(content)
        if found:
            sys.exit("this deck isn't ready to render (pipeline/deck_check.py):\n  - " + "\n  - ".join(found))

    cols = {"kind": args.kind, "layout": args.layout, "content": json.dumps(content, ensure_ascii=False)}
    # Plain SQL on stdout (no JSON wrapper to decode): run it exactly as printed. No row back = it was altered in transit,
    # nothing was inserted -- see guarded_insert().
    print(guarded_insert("render_requests", cols, {"content": "jsonb"}, "id"))


def cmd_insert_sql(args):
    with open(args.content) as f:
        content = json.load(f)
    # The database hands these to Instagram with the images when the draft is posted (reels/supabase/instagram_publish.sql).
    # Reels take no alt text.
    if args.format != "reel":
        found = alt_problems(content.get("alt_text"), len(args.asset_urls))
        if found:
            sys.exit("alt_text in content.json isn't ready (RUNBOOK.md Stage 5):\n  - " + "\n  - ".join(found))

    # feature is NOT NULL on the real table (confirmed 2026-09-04), but slideshow archetypes micro-lesson/technique aren't tied to any single feature the way single-image cards are. Rather than stuffing a topic slug into a column the dashboard may filter on as one of the four real features (agent/flashcards/quizzes/mora), default to the explicit sentinel "general" -- self-evidently not a real feature, so it can't be mistaken for one. The one archetype that DOES have a real feature tie-in, agent-output, should pass --feature agent explicitly.
    feature = args.feature or ("agent" if args.archetype == "agent-output" else "general")

    cols = {
        "format": args.format,
        "feature": feature,
        "status": "pending",
        "headline": content.get("headline") or content.get("quote"),
        "subhead": content.get("subhead") or content.get("support"),
        "caption": args.caption or content.get("caption"),
        "hashtags": pg_text_array(args.hashtags or content.get("hashtags") or []),
        "content_json": json.dumps(content, ensure_ascii=False),
        "asset_urls": pg_text_array(args.asset_urls),
        "topic": args.topic,
        "archetype": args.archetype,
        "layout": args.layout,
        "notes": (open(args.notes_file, encoding="utf-8").read().strip() or None) if args.notes_file else args.notes,
    }
    # Plain SQL on stdout: run it exactly as printed. It returns the new row's id only if every value arrived unchanged;
    # no row back means nothing was inserted (see guarded_insert()), so it's safe to re-run.
    print(guarded_insert("outreach_drafts", cols, {"hashtags": "text[]", "content_json": "jsonb", "asset_urls": "text[]"},
                         "id, status, asset_urls"))


UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def _verdict_die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def cmd_verdict_sql(args):
    """Armaan's verdict on today's image drafts, given in the run's chat: one UPDATE that moves each named draft from
    pending to approved or rejected. Only pending drafts change, so re-running it is harmless; the run compares the
    rows it returns with the ids it named."""
    try:
        with open(args.verdict, encoding="utf-8") as f:
            v = json.load(f)
    except (OSError, ValueError) as e:
        _verdict_die(f"{args.verdict}: {e}")
    if not isinstance(v, dict) or not isinstance(v.get("approved"), list) or not isinstance(v.get("rejected"), list):
        _verdict_die(f'{args.verdict}: expected {{"approved": [draft ids], "rejected": [draft ids]}}')
    pairs = [(i, "approved") for i in v["approved"]] + [(i, "rejected") for i in v["rejected"]]
    if not pairs:
        _verdict_die(f"{args.verdict}: no drafts named")
    ids = [i for i, _ in pairs]
    bad = [i for i in ids if not isinstance(i, str) or not UUID.match(i)]
    if bad:
        _verdict_die(f"{args.verdict}: not a draft id (lowercase uuid): {bad[0]!r}")
    if len(set(ids)) != len(ids):
        _verdict_die(f"{args.verdict}: a draft is named twice")
    values = ", ".join(f"('{i}'::uuid, '{st}')" for i, st in pairs)
    print("update outreach_drafts d set status = v.status, updated_at = now() "
          f"from (values {values}) v(id, status) "
          "where d.id = v.id and d.status = 'pending' returning d.id, d.status;")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    chunk = sub.add_parser("chunk-upload", help="the real path for a real post -- chunked base64, assembled server-side")
    chunk.add_argument("--supabase-url", help="e.g. https://xxxx.supabase.co (or set SUPABASE_URL)")
    chunk.add_argument("--bucket", default=DEFAULT_BUCKET)
    chunk.add_argument("--format", required=True, choices=["single_image", "slideshow", "reel"])
    chunk.add_argument("--slug", required=True)
    chunk.add_argument("--index", type=int, default=1, help="slide number, 1-based (single_image is always 1)")
    chunk.add_argument("--image", required=True, help="path to the rendered JPEG")
    chunk.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE, help="base64 characters per insert statement")
    chunk.add_argument("--out-dir", required=True, help="directory to write the generated .sql files + manifest.json into")
    chunk.set_defaults(func=cmd_chunk_upload)

    up = sub.add_parser("upload-sql", help="build the net.http_post SQL with base64 inlined, no chunking -- tiny test fixtures ONLY, never a real post")
    up.add_argument("--supabase-url", help="e.g. https://xxxx.supabase.co (or set SUPABASE_URL)")
    up.add_argument("--bucket", default=DEFAULT_BUCKET)
    up.add_argument("--format", required=True, choices=["single_image", "slideshow", "reel"])
    up.add_argument("--slug", required=True)
    up.add_argument("--index", type=int, default=1, help="slide number, 1-based (single_image is always 1)")
    up.add_argument("--image", required=True, help="path to the rendered JPEG")
    up.set_defaults(func=cmd_upload_sql)

    rr = sub.add_parser("render-request-sql", help="build the render_requests INSERT SQL for Stage 4 -- content.json embedded safely as jsonb via the same sql_jsonb() used below, so nothing hand-rolls SQL")
    rr.add_argument("--kind", required=True, choices=["single_image", "slideshow"])
    rr.add_argument("--layout", help="single-image layout name; omit for slideshows")
    rr.add_argument("--content", required=True, help="path to content.json")
    rr.set_defaults(func=cmd_render_request_sql)

    ins = sub.add_parser("insert-sql", help="build the outreach_drafts INSERT SQL")
    ins.add_argument("--format", required=True, choices=["single_image", "slideshow", "reel"])
    ins.add_argument("--feature", help="one of agent/flashcards/quizzes/mora; omit for slideshows to default to the 'general' sentinel (or 'agent' automatically for archetype agent-output)")
    ins.add_argument("--topic", help="slideshow topic slug, from topics.json")
    ins.add_argument("--archetype", required=True, choices=["micro-lesson", "technique", "agent-output", "feature-highlight"])
    ins.add_argument("--layout", help="single-image layout name; omit for slideshows")
    ins.add_argument("--content", required=True, help="path to the rendered content JSON")
    ins.add_argument("--caption", help="overrides content.json's caption field if given")
    ins.add_argument("--hashtags", nargs="*", help="overrides content.json's hashtags field if given")
    ins.add_argument("--asset-urls", nargs="+", required=True, help="public_url values from chunk-upload's manifest.json, in slide order")
    ins.add_argument("--notes", help="Stage 3/7 flags to seed the notes column with")
    ins.add_argument("--notes-file", help="read the notes from this text file instead (preferred: no shell quoting to get wrong)")
    ins.set_defaults(func=cmd_insert_sql)

    vs = sub.add_parser("verdict-sql", help="build the UPDATE that records the chat verdict on today's image drafts")
    vs.add_argument("--verdict", required=True, help='JSON file: {"approved": [draft ids], "rejected": [draft ids]}')
    vs.set_defaults(func=cmd_verdict_sql)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
