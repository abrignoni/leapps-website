---
title: "The LEAPPs and LAVA: 2026 in review"
date: 2026-12-18
author: Alexis Brignoni
tags: [LEAPPs, LAVA, iLEAPP, ALEAPP, RLEAPP, VLEAPP, DLEAPP, GLEAPP, community, year in review]
excerpt: 123 people opened a pull request this year, 97 of them for the first time. Two new LEAPPs, a LAVA timeline, and the features I think made the most difference for examiners.
---

# The LEAPPs and LAVA: 2026 in review

![Six bars stand on a tilted sheet over a grid of small crosses, one bar for each year from 2021 to 2026. The first three are short and close in height, the fourth is about twice as tall, the fifth twice that again, and the sixth, shaded red, is the tallest. A red leader line from its top reads 123 in 2026.](/blog/images/2026-12-18-leapps-and-lava-2026-in-review/year-in-review-hero.webp)
*People who opened a pull request on the LEAPPs or LAVA, one bar per year from 2021 to 2026.*

2026 was the biggest year the LEAPPs have ever had. More people sent code, more tools joined the family, and LAVA (the LEAPPs Artifact Viewer App) got a timeline that puts a whole case on one page.

This post is a look back. Some numbers, the new tools, and the features I think made the most difference for examiners. None of it happens without the people who send pull requests, test builds, report bugs and share test data. Thank you.

<video controls preload="none" playsinline poster="https://leapps.org/videos/leapps-2026-in-review.jpg?v=20261223" style="width:100%;height:auto;aspect-ratio:16/9;background:#faf9f4">
  <source src="https://leapps.org/videos/leapps-2026-in-review.mp4?v=20261223" type="video/mp4">
</video>

*The year in 68 seconds, with music.*

## The year in numbers

123 people opened a pull request in 2026, up from 82 in 2025 (50% more). 97 of them had never sent one to these projects before, up from 66 new contributors last year. From 2021 to 2023 it was about 20 people a year. Then 39 in 2024, 82 in 2025 and 123 this year.

| Across the LEAPPs and LAVA, through 18 December | 2025 | 2026 |
| --- | --- | --- |
| Pull requests opened | 502 | 6,046 |
| Pull requests merged | 382 | 5,947 |
| Pull requests from contributors other than me | 469 | 1,125 |
| People who opened a pull request | 82 | 123 |
| First-time contributors | 66 | 97 |

The counts cover iLEAPP, ALEAPP, RLEAPP, VLEAPP, DLEAPP, GLEAPP and LAVA. The opened and merged totals include 7 pull requests from bots; the other rows leave bots out.

I want to be upfront about that first row. Of the 6,046, 4,914 are mine, 1,125 are yours and 7 came from bots. Most of mine I made working with Claude Code, an AI coding agent. It let me open far more pull requests than I ever could by hand. The number I am proudest of is the third row: pull requests from all of you more than doubled.

The artifact count grew too. Counting the artifact entries declared in each tool's modules, iLEAPP went from about 460 at the start of the year to about 1,590, ALEAPP from about 350 to about 2,030, RLEAPP from about 175 to about 520, and VLEAPP from 39 to 216. DLEAPP, new this year, already declares about 1,000.

## 2026, month by month

| Month | What happened |
| --- | --- |
| April and May | iLEAPP 2.3.1 to 2.5.0 and ALEAPP 3.4.1 to 3.6.0. LAVA 0.13 adds PDF export of conversations and a German translation. |
| June | Batch LEAPP 1.0.0 runs any LEAPP over a folder of extractions. |
| July | The LEAPPs move to year-based versions, starting with iLEAPP and ALEAPP 2026.1.0. RLEAPP and VLEAPP finish moving every artifact to LAVA output. LAVA 0.14 adds row tagging and subset export. DLEAPP's first public release. |
| August | 2026.3.0: Signal and Telegram on Android, Apple Unified Logs, Biome on iOS. LAVA 0.15 adds conversation analytics. |
| September | 2026.4.0: raw disk images and E01 files go straight into iLEAPP, ALEAPP, RLEAPP, VLEAPP and DLEAPP. ALEAPP 2026.3.3 adds more than 70 Android parsers. GLEAPP's first release. |
| November | LAVA 2026.1.0 brings a case-wide time window and the Timeline. 2026.5.0 gives iLEAPP, ALEAPP, RLEAPP, VLEAPP and DLEAPP the same new window, by @Johann-PLW. |
| December | 2026.5.1: Windows builds are signed, several LEAPPs get Linux .deb and .rpm packages, ALEAPP reads Android RAM dumps. LEAPP Launcher 2026.1.0. |

## Two new LEAPPs

The family grew from four to six this year.

[DLEAPP](https://leapps.org/blog-post?post=introducing-dleapp) (Desktop Logs Events And Protobuf Parser) covers desktop computers: the apps people install on them, and Windows and macOS system artifacts. It is also the home for parsers that do not fit any other LEAPP. The first public release came out on 27 July with Wire, Discord, Signal and WhatsApp desktop artifacts. Five months later it declares about 1,000 artifacts, reads raw disk images and E01 files, and has parsers for iMessage, Safari and Keychain on macOS, Telegram Desktop, Roblox, PowerShell 7 logs, browser extensions and a long list of Windows system stores. 1,069 pull requests were merged into it this year.

[GLEAPP](https://leapps.org/blog-post?post=introducing-gleapp) (Graphics, Logs, Examination, Automated Processing, Parsing) is for large sets of pictures and video. It hashes and de-duplicates media, pulls metadata, extracts key frames from video, matches against hash lists you supply, and gives you a fast local review gallery with find-similar and video scrubbing. It does no content classification: categorizing is always the examiner's decision. The first release came out on 25 September, and the December release is the first with a signed Windows build.

## Top three for each LEAPP

Picking three is hard when a tool ships hundreds of artifacts in a year. These are the ones I think change an examiner's day the most.

First, what iLEAPP, ALEAPP, RLEAPP, VLEAPP and DLEAPP all got. Raw disk images and E01 files (the EnCase image format most acquisition tools write) open directly with `-t raw`. A new window, a six-step wizard (Case, Source, Artifacts, Review, Run, Results) with light and dark themes, is now the same code in all five, by @Johann-PLW. iLEAPP's 262 artifact categories became 31 and ALEAPP's 380 became 30, so the picker groups artifacts by what they hold. And the Windows builds are now signed.

### iLEAPP (iOS)

1. Apple Unified Logs ship in every build with their own artifacts, and more than 60 Biome streams were added: lock state, location visits, screen time, notifications and more.
2. Encrypted and secure messengers: Signal for iOS with conversation view and attachments, Telegram, Wickr and Session.
3. Find My beacons. The encrypted searchpartyd records are decrypted with the BeaconStore keychain key, giving estimated locations, owned beacons and shared beacons.

### ALEAPP (Android)

1. Signal and Telegram for Android. Signal keeps its messages in a SQLCipher database (SQLite with encryption), and ALEAPP now decrypts it and its attachments and links each message to its media.
2. Android RAM dumps. A new input type, `-t ram`, and a new category of 118 artifacts that read a phone memory dump, by @charpy4n6. Each row gives its byte offset in the dump.
3. Android system stores: App Ops, the notification event log, Job Scheduler, Battery Usage Stats, the critical event log, cell broadcast alerts and many more, with a long run of system store work by @G33KF.

### RLEAPP (returns)

1. New returns: Facebook Messenger, ChatGPT data exports, MeWe, and Synchronoss / Verizon Cloud legal returns, including quarantined CyberTip media surfaced for review.
2. Snapchat was rebuilt. Its CSVs are read by column name instead of position, with new Conversation List, My AI Conversations and Call Logs artifacts and a conversation view.
3. One category per provider. Google, Meta, Snapchat, TikTok and the rest each have one, so the picker matches how a return arrives.

### VLEAPP (vehicles)

1. Vehicle images go straight in. The bundled qnxprobe reader handles QNX file systems, HFS+, APFS and F2FS, and E01 files through ewfprobe.
2. Ford, Hyundai, Nissan, Chrysler, Alfa Romeo and Nuance artifacts all write LAVA output.
3. One category per make: Ford, GM, Stellantis, Hyundai and Kia, Nissan and BMW. Ford PAS log times are now shown both as recorded and as UTC.

### DLEAPP (desktop)

1. macOS coverage: iMessage, Safari and Keychain.
2. Decryption. Signal Desktop with macOS Keychain key recovery, and Windows DPAPI (the Windows feature that encrypts saved secrets with a key tied to the user's password): give one or more Windows passwords and each is tried on every account's master keys.
3. What cleanups leave behind: Chromium tables a history clean misses, event log free space records, PowerShell 7 logs and more than a dozen browser extensions.

### GLEAPP (pictures and video)

1. A review gallery with find-similar on right-click and scrubbing through video with the cursor.
2. Each case starts with the locked category scheme of the examiner's region: Project VIC 2.0 in the US, or one of 16 other countries' and agencies' schemes.
3. Blur and grayscale toggles by @charpy4n6. They change the display only, never the files.

## LAVA

LAVA is the app that opens a LEAPP case and lets you search, filter, tag and export it. It had 183 pull requests this year, up from 33 in 2025, and 65 of the ones merged this year are by @JamesHabben. These are my top three.

1. The Timeline and a case-wide time window. Set a start and end once, and every artifact, the sidebar counts and Find in all artifacts only show events inside it. The Timeline gives each artifact a lane with event counts over time, and its List view puts the events of every shown artifact in one table, in time order, ready to export to CSV or HTML.
2. Tagging and exports you can hand to someone. Tag rows, export just the subset you need, and give a tag a role such as Privileged or Needs review. A withhold export checks that rows you keep do not hold copies of text you withheld.
3. Conversations. The conversation view got analytics, sortable lists and extra columns. Exports come as PDF or HTML that look like the view, tags and colors included, and video and audio play inside the HTML.

LAVA now speaks German, French, Spanish, Portuguese, Italian and Brazilian Portuguese, and it now numbers its releases like the LEAPPs, starting with 2026.1.0 in November.

## Everything else we built

A lot of the year went into small tools around the LEAPPs. All of these are open source on GitHub.

| Tool | What it does |
| --- | --- |
| [LEAPP Launcher](https://github.com/abrignoni/leapp-launcher) | One window that opens, downloads and updates the LEAPPs. First release on 14 December. |
| [Batch LEAPP](https://github.com/abrignoni/batch-leapp) | Runs any LEAPP over a whole folder of extractions. |
| [qnxprobe](https://github.com/abrignoni/qnxprobe) and [ewfprobe](https://github.com/abrignoni/ewfprobe) | Read file systems inside disk images, and E01 files. This is what lets the LEAPPs take an image directly. |
| [regfprobe](https://github.com/abrignoni/regfprobe), [dpapiprobe](https://github.com/abrignoni/dpapiprobe), [cimreader](https://github.com/abrignoni/cimreader), [pstprobe](https://github.com/abrignoni/pstprobe) | Windows registry hives, DPAPI decryption, the WMI repository and Outlook PST and OST files, for DLEAPP and anyone else. |
| [mmkv-parser](https://github.com/abrignoni/mmkv-parser), [hive-parser](https://github.com/abrignoni/hive-parser), [cblite-parser](https://github.com/abrignoni/cblite-parser), [sqlite-wal](https://github.com/abrignoni/sqlite-wal) | App data stores: Tencent MMKV, Flutter Hive boxes, Couchbase Lite, and the earlier states a SQLite write-ahead log still holds. |
| [exoprobe](https://github.com/abrignoni/exoprobe), [chromiumcacheprobe](https://github.com/abrignoni/chromiumcacheprobe), [mediacarve](https://github.com/abrignoni/mediacarve), [heicreader](https://github.com/abrignoni/heicreader), [c2pareader](https://github.com/abrignoni/c2pareader) | Media: rejoin cached video, carve pictures and video by signature, read HEIC, and read Content Credentials (C2PA) that can mark AI-made media. |
| [Known-data logger for Android](https://github.com/abrignoni/known-data-logger) and [for iOS](https://github.com/abrignoni/known-data-logger-ios) | Log each test action on a phone, with a screenshot, so test data comes with a record of what was done and when. |
| [appwalk](https://github.com/abrignoni/appwalk) | Documents what an Android app shows, screen by screen. |
| [LEAPP quality kit](https://github.com/leapps-org/leapp-quality-kit) | The review gate, notes audit and number checks used on artifact pull requests. |

The LEAPPs can also be installed with [Homebrew](https://github.com/leapps-org/homebrew-leapps) on macOS and, new this year, [Scoop](https://github.com/leapps-org/scoop-leapps) on Windows.

## Thank you

104 people besides me had a pull request merged into the LEAPPs or LAVA this year. Some sent one fix. Some sent hundreds. Every one of them counts, and I am grateful.

A few names carried a lot of weight. @Johann-PLW had 256 pull requests merged across seven repositories, from builds and releases to the new window. @JamesHabben had 174, 65 of them in LAVA. @charpy4n6 had 143, including the Android RAM dump artifacts and GLEAPP's review tools. @G33KF had 106 in their first year, much of it new iOS and Android system artifacts. @stark4n6, @danjethh, @ayobamiseun, @OneSixForensics, @prosch88, @Gear-I and @djangofaiola each had a dozen or more.

Thanks also to everyone who never opened a pull request but reported a bug, tested a build, translated LAVA, or shared a test image. Public test data is what lets us check that an artifact says what it should.

## Come build with us

If you have never contributed, 2027 is a good year to start. 97 people sent their first pull request this year. You do not need to write a whole parser: a bug report with the app version, a fix to a column name, or a public test image all help. Pick the LEAPP that matches the evidence you work with, open an issue, and say hi.

You can also bring your own AI coding agent. iLEAPP, ALEAPP, RLEAPP, VLEAPP and DLEAPP each carry a `.claude` folder with the rules we follow and skills for the common jobs: writing a new artifact, validating its file paths against real extractions, running it against a test image, wiring it into LAVA, and checking the sibling LEAPPs for the same fix. Point your agent at them and it works the way we do. The same review applies to every pull request, whoever or whatever wrote it, so read what your agent made before you send it.

See you next year.
