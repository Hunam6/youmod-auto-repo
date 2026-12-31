#!/usr/bin/env python3
"""Update apps.json, config.yml, and README.md after building a channel."""

import argparse
import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BUNDLE_IDS = {
    "release": {
        "standard": "com.google.ios.youtube",
        "all": "com.google.ios.youtube.all",
    },
    "nightly": {
        "standard": "com.google.ios.youtube.nightly",
        "all": "com.google.ios.youtube.nightly.all",
    },
}


def update_apps_json(args, today: str) -> None:
    path = ROOT / "apps.json"
    data = json.loads(path.read_text())

    label = f"YouMod {args.youmod_product_version} ({args.youmod_version})"
    header = f"YouTube {args.yt_ver} + {label}"
    changelog = args.changelog.strip()
    base_desc = f"{header}\n\n{changelog}" if changelog else header

    variants = {
        "standard": (args.standard_url, args.standard_size, base_desc),
        "all": (args.all_url, args.all_size, f"{base_desc}\n\nIncludes MinimalNav & IOSGridView."),
    }

    for preset, (url, size, desc) in variants.items():
        bundle_id = BUNDLE_IDS[args.channel][preset]
        app = next(a for a in data["apps"] if a["bundleIdentifier"] == bundle_id)
        entry = {
            "version": args.yt_ver,
            "buildVersion": args.youmod_version,
            "date": today,
            "localizedDescription": desc,
            "downloadURL": url,
            "size": size,
            "minOSVersion": args.min_os,
        }
        versions = [
            v for v in app["versions"]
            if not (v.get("version") == args.yt_ver and v.get("buildVersion") == args.youmod_version)
        ]
        versions.insert(0, entry)
        app["versions"] = versions[:5]

    path.write_text(json.dumps(data, indent=2) + "\n")


def update_config_yml(args) -> None:
    path = ROOT / "config.yml"
    text = path.read_text()
    updates = {
        f"{args.channel}_youmod_tag": args.youmod_tag,
        f"{args.channel}_youtube_version": args.yt_ver,
    }
    for key, value in updates.items():
        text = re.sub(
            rf'^{key}:.*$',
            f'{key}: "{value}"',
            text,
            flags=re.MULTILINE,
        )
    path.write_text(text)


def update_readme(args, today: str) -> None:
    path = ROOT / "README.md"
    apps = json.loads((ROOT / "apps.json").read_text())["apps"]

    def row(label: str, bundle_id: str) -> str:
        app = next(a for a in apps if a["bundleIdentifier"] == bundle_id)
        if not app["versions"]:
            return f"| {label} | — | — | — | — |"
        v = app["versions"][0]
        return (
            f"| {label} | {v['version']} | {v.get('buildVersion', '—')} "
            f"| {v.get('minOSVersion', '—')} | {v['date']} |"
        )

    table = "\n".join([
        "<!-- BUILDS_START -->",
        "| Channel | YouTube | YouMod | Min iOS | Updated |",
        "| --- | --- | --- | --- | --- |",
        row("Release", BUNDLE_IDS["release"]["standard"]),
        row("Nightly", BUNDLE_IDS["nightly"]["standard"]),
        "<!-- BUILDS_END -->",
    ])
    text = path.read_text()
    text = re.sub(r"<!-- BUILDS_START -->.*?<!-- BUILDS_END -->", table, text, flags=re.DOTALL)
    path.write_text(text)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--channel", required=True, choices=["release", "nightly"])
    p.add_argument("--yt-ver", required=True)
    p.add_argument("--min-os", required=True)
    p.add_argument("--youmod-tag", required=True)
    p.add_argument("--youmod-version", required=True)
    p.add_argument("--youmod-product-version", required=True)
    p.add_argument("--standard-url", required=True)
    p.add_argument("--standard-size", required=True, type=int)
    p.add_argument("--all-url", required=True)
    p.add_argument("--all-size", required=True, type=int)
    p.add_argument("--changelog", default="")
    args = p.parse_args()

    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    update_apps_json(args, today)
    update_config_yml(args)
    update_readme(args, today)


if __name__ == "__main__":
    main()
