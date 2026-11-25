#!/usr/bin/env python3
"""Load one version of the SSV Question Library blocks into a KoboToolbox
Library, with versioned names, tags and a collection per version.

Naming scheme (see ../vocabulary/LIBRARY_VERSIONING.md). The version is given as MAJOR.MINOR.PATCH (1.2.0) or MAJOR.MINOR (1.2):
whatever you type is what names the collection, blocks and tags; the blocks folder is always ../vocabulary/v<MAJOR.MINOR>/library-blocks.
  item        "SSV v1.2.0 · 01 ADM"        (block, one per module)
  tags        ssv, ssv-v1.2.0, ssv-adm
  collection  "SSV v1.2.0"                  (current)
              "SSV v1.1.0 (superseded)"     (earlier versions, kept while forms built from them are in use)

Commands (run from library/):
  python3 load_library_version.py load 1.2.0 [--dry-run] [--replace] [--only ADM TRL]
      Upload ../vocabulary/v1.2/library-blocks/*.xlsx as Library blocks, name and tag them, and put
      them in the "SSV v1.2.0" collection.
      A block whose versioned name already exists is skipped, so re-running is safe;
      --replace overwrites its content in place (same uid, name, tags, collection).
  python3 load_library_version.py adopt 1.2.0 [--dry-run]
      Rename blocks that were uploaded by hand under their file names
      (01_ssv_adm_block ...) to the versioned scheme, tag them, and move them
      into the version's collection. Nothing is deleted or re-uploaded, so
      forms already built from them are untouched.
  python3 load_library_version.py supersede 1.1.0 [--dry-run]
      Rename the collection "SSV v1.1.0" to "SSV v1.1.0 (superseded)" and tag its
      items ssv-superseded.
  python3 load_library_version.py share 1.2.0 --all | --users anne bob [--dry-run]
      Give accounts view access to the collection (and so its blocks), so it shows under
      Add from Library. Run it again after new accounts are created.
  python3 load_library_version.py status
      List the SSV collections and blocks on the server.

Environment: KOBO_URL (default https://kf.kobotoolbox.org), KOBO_TOKEN (owner's API token).
`load --dry-run` needs no token; the other commands read the server even in a dry run.
"""
import glob
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
FILE_RE = re.compile(r"^(\d\d)_ssv_([a-z]+)_block(?:\.xlsx)?$")
SUPERSEDED = " (superseded)"


def blocks_dir(version):
    major_minor = ".".join(version.split(".")[:2])      # 1.2.0 -> vocabulary/v1.2/library-blocks
    d = os.path.join(HERE, "..", "vocabulary", f"v{major_minor}", "library-blocks")
    if not os.path.isdir(d):
        raise SystemExit(f"no blocks folder for v{version}: {d}")
    return d


def item_name(version, order, prefix):
    return f"SSV v{version} · {order} {prefix.upper()}"


def tags(version, prefix, superseded=False):
    t = ["ssv", f"ssv-v{version}", f"ssv-{prefix}"]
    return ",".join(t + (["ssv-superseded"] if superseded else []))


def coll_name(version):
    return f"SSV v{version}"


class Kobo:
    def __init__(self, dry_run):
        if not KOBO_TOKEN:
            raise SystemExit("Set KOBO_TOKEN (and KOBO_URL for a server other than kf.kobotoolbox.org).")
        self.dry = dry_run
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Token {KOBO_TOKEN}", "Accept": "application/json"})

    def call(self, method, path, write=False, **kw):
        url = path if path.startswith("http") else f"{KOBO_URL}/api/v2/{path}"
        if write and self.dry:
            print(f"  [dry-run] {method} {url.replace(KOBO_URL, '')} {kw.get('json', '')}")
            return {"uid": "DRYRUN", "url": f"{KOBO_URL}/api/v2/assets/DRYRUN/"}
        r = self.s.request(method, url, timeout=120, **kw)
        if r.status_code >= 400:
            raise SystemExit(f"{method} {url} -> {r.status_code}: {r.text[:500]}")
        return r.json() if r.content else None

    def assets(self, query):
        out, url = [], f"assets/?q={query}&limit=200&format=json"
        while url:
            page = self.call("GET", url)
            for a in page["results"]:   # listing URLs carry ?format=json; keep the bare asset URL
                a["url"] = a["url"].split("?")[0]
            out += page["results"]
            url = page.get("next")
        return out

    def library_items(self):
        """Blocks and single questions: Kobo stores a one-question upload (e.g. ELI) as a question."""
        return self.assets("asset_type:block") + self.assets("asset_type:question")

    def collection(self, name, create=True):
        for c in self.assets("asset_type:collection"):
            if c["name"] == name:
                return c
        if not create:
            return None
        print(f"create collection '{name}'")
        return self.call("POST", "assets/", write=True, json={"asset_type": "collection", "name": name,
                                                               "settings": {"description": f"Standardized Survey Vocabulary, {name}"},
                                                               "tag_string": "ssv," + re.sub(r"^SSV (v[\d.]+).*", r"ssv-\1", name)})

    def import_block(self, path, destination=None):
        """Upload one XLSForm to the Library (or over an existing asset with destination); returns its uid."""
        if self.dry:
            print(f"  [dry-run] POST /api/v2/imports/ library=true file={os.path.basename(path)}" + (f" destination={destination}" if destination else ""))
            return "DRYRUN"
        data = {"library": "true"}
        if destination:
            data["destination"] = destination
        uid = None
        for attempt in range(1, 4):           # a busy server sometimes answers without a task; try again
            with open(path, "rb") as fh:
                task = self.call("POST", "imports/", data=data,
                                 files={"file": (os.path.basename(path), fh,
                                                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
            uid = (task or {}).get("uid") or ((task or {}).get("url") or "").rstrip("/").split("/")[-1]
            if uid:
                break
            print(f"  import of {os.path.basename(path)}: no task id in the answer ({str(task)[:200]}); retry {attempt}/3")
            time.sleep(5 * attempt)
        if not uid:
            raise SystemExit(f"import of {path}: the server's answer has no task id: {str(task)[:500]}")
        for _ in range(60):
            st = self.call("GET", f"imports/{uid}/")
            if st["status"] == "complete":
                created = st.get("messages", {}).get("created") or st.get("messages", {}).get("updated") or []
                if not created:
                    raise SystemExit(f"import of {path} completed but created nothing: {st.get('messages')}")
                return created[0]["uid"]
            if st["status"] == "error":
                raise SystemExit(f"import of {path} failed: {st.get('messages')}")
            time.sleep(2)
        raise SystemExit(f"import of {path} did not finish in 2 minutes")

    def patch(self, uid, **fields):
        return self.call("PATCH", f"assets/{uid}/", write=True, json=fields)


def cmd_load(version, dry, only, replace=False):
    files = sorted(glob.glob(os.path.join(blocks_dir(version), "*_block.xlsx")))
    plan = []
    for f in files:
        m = FILE_RE.match(os.path.basename(f))
        if m and (not only or m.group(2).upper() in only):
            plan.append((f, m.group(1), m.group(2)))
    if dry and not KOBO_TOKEN:
        print(f"[dry-run, no server] would load {len(plan)} blocks into collection '{coll_name(version)}':")
        for f, order, prefix in plan:
            print(f"  {os.path.basename(f):26} -> '{item_name(version, order, prefix)}'  tags {tags(version, prefix)}")
        return
    k = Kobo(dry)
    coll = k.collection(coll_name(version))
    have = {a["name"]: a for a in k.library_items()}
    for f, order, prefix in plan:
        name = item_name(version, order, prefix)
        dest = None
        if name in have:
            if not replace:
                print(f"skip   {name} (already in the Library; --replace overwrites its content)")
                continue
            dest = have[name]["url"]
        uid = k.import_block(f, destination=dest)
        k.patch(uid, name=name, tag_string=tags(version, prefix), parent=coll["url"])
        verb = "replaced" if dest else "loaded"
        print(f"would {verb[:-1]} {name}" if dry else f"{verb} {name} -> {KOBO_URL}/#/library/asset/{uid}")


def cmd_adopt(version, dry):
    k = Kobo(dry)
    found = [a for a in k.library_items() if FILE_RE.match(a["name"])]
    if not found:
        print("no blocks named NN_ssv_<module>_block found; nothing to adopt")
        return
    coll = k.collection(coll_name(version))
    for a in sorted(found, key=lambda x: x["name"]):
        order, prefix = FILE_RE.match(a["name"]).groups()
        name = item_name(version, order, prefix)
        print(f"rename '{a['name']}' -> '{name}'")
        k.patch(a["uid"], name=name, tag_string=tags(version, prefix), parent=coll["url"])


def cmd_supersede(version, dry):
    k = Kobo(dry)
    coll = k.collection(coll_name(version), create=False)
    if not coll:
        print(f"no collection '{coll_name(version)}' (already superseded, or never adopted)")
        return
    print(f"rename collection '{coll['name']}' -> '{coll['name']}{SUPERSEDED}'")
    k.patch(coll["uid"], name=coll["name"] + SUPERSEDED, tag_string=f"ssv,ssv-v{version},ssv-superseded")
    for a in k.assets(f"parent__uid:{coll['uid']}"):
        m = re.match(r"^SSV v[\d.]+ · \d\d ([A-Z]+)$", a["name"])
        if m:
            k.patch(a["uid"], tag_string=tags(version, m.group(1).lower(), superseded=True))
    print(f"tagged the collection's blocks ssv-superseded")


def cmd_share(version, dry, users, everyone):
    """Give users 'view' on the collection (Kobo hands it to the blocks inside), so it appears under Add from Library."""
    k = Kobo(dry)
    coll = k.collection(coll_name(version), create=False)
    if not coll:
        raise SystemExit(f"no collection '{coll_name(version)}' on the server; run: load {version}")
    perm = f"{KOBO_URL}/api/v2/permissions/view_asset/"
    if everyone:
        users, url = [], "users/?limit=200"
        while url:
            page = k.call("GET", url)
            users += [u["username"] for u in page["results"] if u.get("is_active", True) and u["username"] != "AnonymousUser"]
            url = page.get("next")
    assigned = {a["user"].rstrip("/").rsplit("/", 1)[-1] for a in k.call("GET", f"assets/{coll['uid']}/permission-assignments/")
                if a["permission"] == perm}
    for user in sorted(set(users) - assigned):
        k.call("POST", f"assets/{coll['uid']}/permission-assignments/", write=True,
               json={"user": f"{KOBO_URL}/api/v2/users/{user}/", "permission": perm})
        print(f"shared '{coll['name']}' with {user}")
    print(f"{len(assigned & set(users))} already had access; {len(set(users) - assigned)} newly shared. "
          "Run `share --all` again whenever accounts are added.")


def cmd_status():
    k = Kobo(True)
    for c in sorted(k.assets("asset_type:collection"), key=lambda x: x["name"]):
        if c["name"].startswith("SSV"):
            n = len(k.assets(f"parent__uid:{c['uid']}"))
            print(f"collection  {c['name']:28} {n:3} items")
    loose = [a["name"] for a in k.library_items() if FILE_RE.match(a["name"])]
    if loose:
        print(f"{len(loose)} blocks still under file names (run: adopt 1.2.0): {', '.join(sorted(loose)[:3])} ...")


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("load", "adopt", "supersede", "status", "share"):
        raise SystemExit(__doc__)
    dry = "--dry-run" in a
    only = {x.upper() for x in a[a.index("--only") + 1:] if not x.startswith("--")} if "--only" in a else set()
    if a[0] == "status":
        return cmd_status()
    if len(a) < 2 or not re.fullmatch(r"\d+\.\d+(\.\d+)?", a[1]):
        raise SystemExit(f"usage: {a[0]} <version, e.g. 1.2.0>")
    {"load": lambda: cmd_load(a[1], dry, only, "--replace" in a), "adopt": lambda: cmd_adopt(a[1], dry),
     "supersede": lambda: cmd_supersede(a[1], dry),
     "share": lambda: cmd_share(a[1], dry, [x for x in a[a.index("--users") + 1:] if not x.startswith("--")] if "--users" in a else [],
                                "--all" in a)}[a[0]]()


if __name__ == "__main__":
    main()
