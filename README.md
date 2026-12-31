# YouTube Tweaked Repo

Automated [YouMod](https://github.com/Tonwalter888/YouMod) IPA builds for AltStore, SideStore, and Feather — with **Release** and **Nightly** channels in both **Standard** and **All Tweaks** presets.

## Add to AltStore / SideStore / Feather

Add this source URL in your sideloading app's **Sources** / **Repos** tab (once the repository is public):

```
https://raw.githubusercontent.com/Hunam6/youmod-auto-repo/main/apps.json
```

All four apps install as **YouTube** on your home screen and use separate bundle IDs so they appear cleanly in the store (and can be installed side by side if desired):

| Store App | Channel | Preset | Bundle ID |
| --- | --- | --- | --- |
| **YouTube Tweaked** *(Recommended)* | Release | YouMod defaults | `com.google.ios.youtube` |
| **YouTube Tweaked — All Tweaks** | Release | Defaults + MinimalNav & IOSGridView | `com.google.ios.youtube.all` |
| **YouTube Tweaked (Nightly)** | Nightly | YouMod defaults + latest YouTube IPA | `com.google.ios.youtube.nightly` |
| **YouTube Tweaked — All Tweaks (Nightly)** | Nightly | All tweaks + latest YouTube IPA | `com.google.ios.youtube.nightly.all` |

## Current Builds

<!-- BUILDS_START -->
| Channel | YouTube | YouMod | Min iOS | Updated |
| --- | --- | --- | --- | --- |
| Release | 21.51.1 | 2026.12.31-1 | 17.0 | 2026-12-31 |
| Nightly | 21.51.1 | 2026.12.31-1 | 17.0 | 2026-12-31 |
<!-- BUILDS_END -->

## Included Tweaks

### Standard (`YouTube Tweaked`) — YouMod defaults
- [YouMod](https://github.com/Tonwalter888/YouMod) — ad removal, SponsorBlock, DeArrow, background playback, PiP captions, downloads, OLED theme & UI customization
- [YTUHD](https://github.com/ZomkaDEV/YTUHD-builder) — unlocks 1440p / 2160p playback
- [Return YouTube Dislikes](https://github.com/PoomSmart/Return-YouTube-Dislikes) — restores dislike counts
- [DontEatMyContent](https://github.com/therealFoxster/DontEatMyContent) — prevents notch / Dynamic Island cropping
- [YTweaks](https://github.com/fosterbarnes/YTweaks), [YouSlider](https://github.com/PoomSmart/YouSlider) (+ Alderis), [Gonerino](https://github.com/castdrian/Gonerino), [youtube-native-share](https://github.com/jkhsjdhjs/youtube-native-share), [VolumeBoostYT](https://github.com/irum0320/VolumeBoostYT)
- [YouGroupSettings](https://github.com/PoomSmart/YouGroupSettings) & UncappedAVPlayer (runtime helpers)

### All Tweaks (`YouTube Tweaked — All Tweaks`)
Everything above, plus:
- [MinimalNav](https://github.com/TributeOne/MinimalNav) — hides the bottom tab bar and adds a profile button next to search
- [IOSGridView](https://github.com/TributeOne/IOSGridView) — 2-column iPad-style home feed grid on iPhone

## How Updates Work

- A daily GitHub Actions job (`check.yml`) checks `Tonwalter888/YouMod` for new releases and `decrypt.stream` for newer YouTube IPAs.
- **Release** rebuilds when YouMod publishes a new release or when you change `release_youtube_ipa_url` in `config.yml`.
- **Nightly** rebuilds whenever YouMod **or** the latest YouTube IPA updates.
- You can also trigger any channel manually from the **Actions** tab.

## Credits

- [Tonwalter888](https://github.com/Tonwalter888) & the [YouMod](https://github.com/Tonwalter888/YouMod) team (`grohit1810`, `ZomkaDEV`) — YouMod and its IPA build pipeline
- [MountainofPenguin](https://github.com/MountainofPenguin/Altstore-Repository) — inspiration for the auto-updating AltStore repository setup
- [ZomkaDEV/celadon](https://github.com/ZomkaDEV/celadon) — IPA tweak injector
- [PoomSmart](https://github.com/PoomSmart), [therealFoxster](https://github.com/therealFoxster), [fosterbarnes](https://github.com/fosterbarnes), [castdrian](https://github.com/castdrian), [jkhsjdhjs](https://github.com/jkhsjdhjs), [irum0320](https://github.com/irum0320), [TributeOne](https://github.com/TributeOne) — bundled tweaks
