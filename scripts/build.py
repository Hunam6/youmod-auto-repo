#!/usr/bin/env python3
"""Check upstream versions and build/publish YouMod IPAs for AltStore/SideStore/Feather."""

import datetime
import json
import os
import plistlib
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
YOUMOD_REPO = "Tonwalter888/YouMod"
DECRYPT_URL = "https://decrypt.stream/api/v1/download/com.google.ios.youtube"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# channel -> (standard bundle id, all-tweaks bundle id)
CHANNELS = {
    "release": ("com.google.ios.youtube", "com.google.ios.youtube.all"),
    "nightly": ("com.google.ios.youtube.nightly", "com.google.ios.youtube.nightly.all"),
}

STANDARD_TWEAKS = [
    ("gh", YOUMOD_REPO, None, "*_iphoneos-arm64.deb", "youmod.deb"),
    ("apt", "https://repo.chariz.com", "com.ps.yougroupsettings", "ygs.deb"),
    ("apt", "https://repo.chariz.com", "weeb.lillie.youtubedislikesreturn", "ryd.deb"),
    ("apt", "https://poomsmart.github.io/repo", "com.ps.uncappedavplayer", "uncapavplayer.deb"),
    ("gh", "ZomkaDEV/YTUHD-builder", "nightly", "*_sideload.deb", "ytuhd.deb"),
    ("apt", "https://poomsmart.github.io/repo", "com.ps.youslider", "youslider.deb"),
    ("url", "https://github.com/Tonwalter888/Tonwalter888.github.io/raw/refs/heads/main/debs/alderis.deb", "alderis.deb"),
    ("gh", "therealFoxster/DontEatMyContent", None, "*_iphoneos-arm64.deb", "demc.deb"),
    ("gh", "fosterbarnes/YTweaks", None, "YTweaks-Rootless.deb", "ytweaks.deb"),
    ("gh", "castdrian/Gonerino", None, "*_iphoneos-arm64.deb", "gonerino.deb"),
    ("gh", "jkhsjdhjs/youtube-native-share", None, "*_iphoneos-arm64.deb", "ytnativeshare.deb"),
    ("gh", "irum0320/VolumeBoostYT", None, "*_iphoneos-arm64.deb", "volboostyt.deb"),
]

EXTRA_TWEAKS = [
    ("gh", "TributeOne/MinimalNav", None, "*-rootless.deb", "minimalnav.deb"),
    ("gh", "TributeOne/IOSGridView", None, "*-rootless.deb", "iosgridview.deb"),
]


def run(cmd, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kwargs)


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def latest_youmod() -> tuple[str, str, str, str]:
    raw = run(["gh", "api", f"repos/{YOUMOD_REPO}/releases/latest"], capture_output=True, text=True).stdout
    data = json.loads(raw)
    tag = data["tag_name"]
    ver = tag.lstrip("v")
    m = re.search(r"v?(\d+\.\d+(?:\.\d+)?)", data.get("name") or "")
    prod = m.group(1) if m else ver
    body = data.get("body") or ""
    body = re.sub(r"__\[([^\]]+)\]\([^)]+\)__", r"\1", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    body = re.sub(r"[_*]{1,2}([^_*]+)[_*]{1,2}", r"\1", body).strip()
    return tag, ver, prod, body


def latest_decrypt_yt_version() -> str | None:
    proc = subprocess.run(
        ["curl", "-fsSI", "-A", USER_AGENT, DECRYPT_URL],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    m = re.search(r"YouTube_([0-9.]+)_", proc.stdout, re.IGNORECASE)
    return m.group(1) if m else None


def release_exists(tag: str) -> bool:
    return subprocess.run(["gh", "release", "view", tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def tracked(apps: list[dict], channel: str) -> tuple[str | None, str | None]:
    app = next(a for a in apps if a["bundleIdentifier"] == CHANNELS[channel][0])
    if not app["versions"]:
        return None, None
    v = app["versions"][0]
    return v.get("version"), v.get("buildVersion")


def cmd_check() -> None:
    apps = json.loads((ROOT / "apps.json").read_text())["apps"]
    ym_tag, ym_ver, _, _ = latest_youmod()
    yt_latest = latest_decrypt_yt_version()
    log(f"Upstream YouMod: {ym_tag} | Upstream YouTube: {yt_latest or 'unknown'}")

    needed = []

    rel_yt, rel_ym = tracked(apps, "release")
    if rel_ym != ym_ver or not rel_yt or not release_exists(f"release-{ym_tag}-yt{rel_yt}"):
        log(f"Release needs build (tracked: {rel_ym} / {rel_yt})")
        needed.append("release")
    else:
        log(f"Release is up to date ({rel_ym} / {rel_yt})")

    nig_yt, nig_ym = tracked(apps, "nightly")
    target_yt = yt_latest or nig_yt
    if not yt_latest:
        log("::warning::Could not parse YouTube version from decrypt.stream; checking nightly by YouMod version only.")
    if (
        nig_ym != ym_ver
        or not target_yt
        or nig_yt != target_yt
        or not release_exists(f"nightly-{ym_tag}-yt{target_yt}")
    ):
        log(f"Nightly needs build (tracked: {nig_ym} / {nig_yt} -> {ym_ver} / {target_yt})")
        needed.append("nightly")
    else:
        log(f"Nightly is up to date ({nig_ym} / {nig_yt})")

    print(" ".join(needed))


def version_key(ver: str) -> list[tuple[int, int | str]]:
    return [(0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"(\d+)", ver)]


def download_tweaks(specs: list[tuple], dest: Path, apt_cache: dict[str, str]) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    files = []
    for spec in specs:
        kind = spec[0]
        out = dest / spec[-1]
        if kind == "gh":
            _, repo, tag, pattern, _ = spec
            cmd = ["gh", "release", "download"]
            if tag:
                cmd.append(tag)
            cmd += ["--repo", repo, "--pattern", pattern, "--output", str(out), "--clobber"]
            run(cmd)
        elif kind == "apt":
            _, base_url, package, _ = spec
            if base_url not in apt_cache:
                apt_cache[base_url] = http_get(f"{base_url}/Packages").decode("utf-8", errors="replace")
            matches = []
            for stanza in apt_cache[base_url].split("\n\n"):
                fields = dict(re.findall(r"^([A-Za-z-]+):\s*(.+)$", stanza, re.MULTILINE))
                if fields.get("Package") == package and fields.get("Architecture") == "iphoneos-arm64":
                    matches.append((version_key(fields.get("Version", "0")), fields["Filename"]))
            if not matches:
                sys.exit(f"APT package not found: {package} in {base_url}")
            filename = max(matches, key=lambda x: x[0])[1]
            out.write_bytes(http_get(urllib.parse.urljoin(f"{base_url}/", filename)))
        elif kind == "url":
            _, url, _ = spec
            out.write_bytes(http_get(url))
        files.append(out)
    return files


def read_release_ipa_url() -> str:
    text = (ROOT / "config.yml").read_text()
    m = re.search(r'^release_youtube_ipa_url:\s*["\']([^"\']+)["\']', text, re.MULTILINE)
    if not m:
        sys.exit("release_youtube_ipa_url not found in config.yml")
    return m.group(1)


def download_and_inspect_ipa(url: str) -> tuple[str, str]:
    log(f"Downloading IPA from {url}")
    run(["curl", "-fsSL", "--retry", "3", "--retry-all-errors", "-A", USER_AGENT, url, "-o", "youtube.ipa"])
    if not zipfile.is_zipfile("youtube.ipa"):
        sys.exit("Downloaded file is not a valid IPA/ZIP archive")
    extract_dir = Path("ytextracted")
    with zipfile.ZipFile("youtube.ipa") as zf:
        for member in ("Payload/YouTube.app/Info.plist", "Payload/YouTube.app/YouTube"):
            zf.extract(member, extract_dir)
    info = plistlib.loads((extract_dir / "Payload/YouTube.app/Info.plist").read_bytes())
    yt_ver = info.get("CFBundleShortVersionString") or info.get("CFBundleVersion")
    min_os = info.get("MinimumOSVersion") or "15.0"
    log(f"Detected YouTube {yt_ver} (min iOS {min_os})")
    return yt_ver, min_os


def build_variant(bundle_id: str, out_ipa: Path, debs: list[Path]) -> None:
    stage = Path("stage.ipa")
    stage.unlink(missing_ok=True)
    out_ipa.unlink(missing_ok=True)
    run(["celadon", "-i", "youtube.ipa", "-o", str(stage), "-uwef", *[str(d) for d in debs], "-n", "YouTube", "-b", bundle_id])
    run(["python3", "YouMod/tools/machohdr.py", "check", "ytextracted/Payload/YouTube.app/YouTube", str(stage), str(out_ipa)])
    proc = subprocess.run(["zip", "-d", str(out_ipa), "Payload/*.app/SC_Info/*"])
    if proc.returncode not in (0, 12):
        sys.exit(f"zip -d failed with exit code {proc.returncode}")
    with zipfile.ZipFile(out_ipa) as zf:
        if any(re.match(r"^Payload/[^/]+/SC_Info/", n) for n in zf.namelist()):
            sys.exit(f"SC_Info is still in {out_ipa}")
    stage.unlink(missing_ok=True)


def publish_release(channel: str, tag: str, title: str, notes: str, files: list[Path]) -> None:
    paths = [str(f) for f in files]
    if release_exists(tag):
        run(["gh", "release", "upload", tag, *paths, "--clobber"])
        run(["gh", "release", "edit", tag, "--title", title, "--notes", notes])
    else:
        flag = "--prerelease" if channel == "nightly" else "--latest"
        run(["gh", "release", "create", tag, *paths, "--title", title, "--notes", notes, flag])


def update_apps_json(channel: str, yt_ver: str, min_os: str, ym_ver: str, ym_prod: str, changelog: str, tag: str, std_ipa: Path, all_ipa: Path) -> None:
    path = ROOT / "apps.json"
    data = json.loads(path.read_text())
    repo = os.environ["GITHUB_REPOSITORY"]
    base_url = f"https://github.com/{repo}/releases/download/{tag}"
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

    header = f"YouTube {yt_ver} + YouMod {ym_prod} ({ym_ver})"
    base_desc = f"{header}\n\n{changelog}" if changelog else header

    std_id, all_id = CHANNELS[channel]
    variants = [
        (std_id, std_ipa, base_desc),
        (all_id, all_ipa, f"{base_desc}\n\nIncludes MinimalNav & IOSGridView."),
    ]
    for bundle_id, ipa, desc in variants:
        app = next(a for a in data["apps"] if a["bundleIdentifier"] == bundle_id)
        entry = {
            "version": yt_ver,
            "buildVersion": ym_ver,
            "date": today,
            "localizedDescription": desc,
            "downloadURL": f"{base_url}/{ipa.name}",
            "size": ipa.stat().st_size,
            "minOSVersion": min_os,
        }
        versions = [v for v in app["versions"] if (v.get("version"), v.get("buildVersion")) != (yt_ver, ym_ver)]
        versions.insert(0, entry)
        app["versions"] = versions[:5]

    path.write_text(json.dumps(data, indent=2) + "\n")


def cmd_build(channels: list[str]) -> None:
    apt_cache: dict[str, str] = {}
    std_debs = download_tweaks(STANDARD_TWEAKS, Path("debs/standard"), apt_cache)
    extra_debs = download_tweaks(EXTRA_TWEAKS, Path("debs/extra"), apt_cache)
    ym_tag, ym_ver, ym_prod, changelog = latest_youmod()

    out_dir = Path("out")
    out_dir.mkdir(exist_ok=True)
    last_url = None
    yt_ver = min_os = ""

    for ch in channels:
        if ch not in CHANNELS:
            sys.exit(f"Unknown channel: {ch}")
        log(f"=== Building channel: {ch} ===")
        url = read_release_ipa_url() if ch == "release" else DECRYPT_URL
        if url != last_url:
            yt_ver, min_os = download_and_inspect_ipa(url)
            last_url = url

        std_id, all_id = CHANNELS[ch]
        std_ipa = out_dir / f"YouTubeTweaked_{yt_ver}_{ym_ver}_{ch}.ipa"
        all_ipa = out_dir / f"YouTubeTweakedAll_{yt_ver}_{ym_ver}_{ch}.ipa"
        build_variant(std_id, std_ipa, std_debs)
        build_variant(all_id, all_ipa, std_debs + extra_debs)

        tag = f"{ch}-{ym_tag}-yt{yt_ver}"
        title = f"YouTube Tweaked ({ch}) — YT {yt_ver} / YouMod {ym_prod}"
        notes = (
            f"Auto-built YouMod {ym_ver} ({ym_tag}) for YouTube {yt_ver} (min iOS {min_os}).\n\n"
            f"- **{std_ipa.name}** — Standard preset (YouMod defaults)\n"
            f"- **{all_ipa.name}** — All Tweaks preset (+ MinimalNav & IOSGridView)"
        )
        publish_release(ch, tag, title, notes, [std_ipa, all_ipa])
        update_apps_json(ch, yt_ver, min_os, ym_ver, ym_prod, changelog, tag, std_ipa, all_ipa)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: build.py check | build <channel>...")
    cmd = sys.argv[1]
    if cmd == "check":
        cmd_check()
    elif cmd == "build":
        cmd_build(sys.argv[2:])
    else:
        sys.exit(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
