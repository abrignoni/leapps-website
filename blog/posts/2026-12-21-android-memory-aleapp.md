---
title: Reading Android RAM with ALEAPP
date: 2026-12-21
author: charpy4n6
tags: [ALEAPP, Android, memory, RAM, artifacts, research]
excerpt: ALEAPP can now read a full Android RAM dump and report what it finds. Here is what memory is, how a memory image is captured, and how the new Android Memory artifacts were built and checked.
---

# Reading Android RAM with ALEAPP

ALEAPP can now read a full Android RAM dump and report what it finds, through a new set of **Android Memory** artifacts. A phone's memory holds what the phone was doing at the moment it was captured: open apps, recent messages, database pages, logs and settings. Some of that never reaches storage, or is gone from storage by the time an examiner gets there.

The released version is a joint effort. I wrote the original parser and the first set of artifacts, opened a pull request, and figured the hard part was over. Then **Alexis Brignoni**, who leads the LEAPPs project, said he'd take a look. Fifty-seven commits later, he was done looking. The artifacts are now more accurate, more careful about what they claim, and able to read more of the dump. My original code is doing fine and has asked for some privacy.

This post covers what memory is, how a memory image is captured, what the new modules pull out of it, and how the artifacts were built and checked.

## What memory is

Memory (RAM) is the phone's short-term workspace. Storage keeps files when the power is off; RAM holds whatever the phone is working on right now, and it is lost when the phone loses power.

When an app opens a message thread, the database pages behind that thread are read into RAM. When the system writes a log line or reads a setting, that text sits in RAM too. Memory is reused constantly, so a dump holds a mix of current data and older fragments that have not yet been overwritten.

A memory dump is one large file, a copy of the phone's RAM taken at one moment. Our Pixel 7 test dump, for example, is about 8.4 GB. It has no folders or file names. To make sense of it, a tool has to work out how the phone's operating system laid out that memory, then recognize the data structures inside it.

That is the difference from a normal ALEAPP run. A file system extraction hands ALEAPP named databases and files. A memory dump hands it raw pages, and the artifacts have to find and rebuild the records themselves.

![A file system extraction gives ALEAPP named folders and files; a RAM dump gives it one large file of unlabeled memory pages](/blog/images/2026-12-21-android-memory-aleapp/storage-vs-memory.svg)

*Figure 1: What ALEAPP receives from a file system extraction compared with a RAM dump*

## Capturing the memory

MSAB's XRY can extract the memory on some devices, and since version 10.9 it has [a filter that lists the device profiles with RAM extraction support](https://www.msab.com/updates/introducing-xry-10-9/). MSAB has also written about [ways to capture RAM from Android phones](https://www.msab.com/blog/capturing-ram-in-android-systems-simplified/), including Samsung's upload mode.

The Android Memory modules take the resulting dump file as their input. ALEAPP now has a RAM dump input type for this: the ALEAPP window recognizes a RAM dump when you select the file, and on the command line you use `-t ram`. The dump is read in place through a link instead of being copied into the report first. If the computer does not allow the link, ALEAPP copies the file and says so in the run log.

The modules were developed with dumps from three Samsung phones (Galaxy S10, S20 and S21 Ultra). A Google Pixel 7 dump was also tried during development, because Samsung and Pixel phones lay out memory differently. The notes in the released artifacts list Samsung Android 9 and 13 as the versions they were run on, so treat results from any other phone as untested.

## What the Android Memory modules find

The work adds 118 Android Memory artifacts to ALEAPP. They fall into a few broad groups:

| Group | Examples | Where it comes from in memory |
| --- | --- | --- |
| App data | SMS, Google Messages, WhatsApp, call log, contacts, Gmail, Google Photos, MediaStore | Database pages that were loaded into RAM, matched to the app's known tables |
| Accounts and security | Account tokens, cookies, Play Protect, SIM details | Database pages and settings |
| System activity | Android logs, Activity Manager events, boot records, downloads, installed apps | Log records and system files held in memory |
| Settings | System properties, app preference files | Text and binary XML settings found in memory |
| Kernel view | Running processes, the kernel log | The Linux kernel's own structures |
| Media | Pictures and videos found in memory | Media files carved from memory pages |

Every row in the report says where in the dump it was found, so an examiner can go back to the exact spot and check it. When a record that made it into the report is damaged or cut short, the report says so instead of filling in the gap.

Results depend heavily on the phone and on what it was doing when the image was taken. No single dump will fill every artifact, and several artifacts are for apps found only on Samsung phones.

## How the artifacts were built

The work started as a standalone Python parser for Android RAM dumps and was then brought into ALEAPP as its own set of modules. The process ran roughly like this:

![The five stages from a RAM dump to an ALEAPP report: map the memory, find known data, match records to the app, report in ALEAPP, then test and review](/blog/images/2026-12-21-android-memory-aleapp/dump-to-report.svg)

*Figure 2: How a RAM dump becomes rows in an ALEAPP report*

1. **Read the dump as the phone saw it.** The parser finds the kernel's page tables, the map the phone uses to translate memory addresses. With that map, scattered pages can be put back in the order a process saw them.
2. **Find known kinds of data.** The parser looks for structures with a recognizable shape: SQLite database pages, Android log records, settings files, images and kernel records. It does not rely on plain keyword searches.
3. **Match records to the right app.** A database page in memory has no file name. The parser compares each page's rows with the table layouts of known apps, and only labels a row when the layout fits. A row that fits no known table is not given column names.
4. **Turn each source into an ALEAPP artifact.** Each artifact declares its name, category, output columns and notes, then hands its rows to ALEAPP's normal HTML and LAVA reports. That keeps the memory results alongside the rest of an ALEAPP case.
5. **Test against real dumps.** Changes were run against real dumps and the rows in the report were checked. Automated tests cover the parser's building blocks so later changes do not break them.
6. **Review in the open.** The modules were submitted to ALEAPP as [pull request #2489](https://github.com/abrignoni/ALEAPP/pull/2489). Alexis Brignoni did far more than review it: 57 of its 62 commits are his. He merged it on December 15, 2026, then kept going with six more pull requests, listed under Sources.

A lot of the work was in step 3 and step 5. Real memory is messy: pages are partly overwritten, table definitions are damaged, and dates can be corrupted. Each round of testing found cases where the parser had been too strict and missed good rows, or too loose and labeled something wrong.

## What Alexis added

Much of what makes these artifacts dependable came from Alexis, during the review and after the merge. His main additions were:

- **Swapped-out memory.** Android compresses pages it is not using and keeps them in a part of RAM called zram. ALEAPP can now read many of those pages back for two things: process command lines and log messages.
- **Records that cross a page edge.** A record cut off at the end of one page can now be finished from the next page of the same file, even when that page is somewhere else in the dump.
- **Stricter joins.** Details from two tables, such as a WhatsApp message and its chat, are combined only when both come from the same known database. The same row in two users' databases stays two rows.
- **Fewer false records.** Checks for impossible lengths and cut-off values are stricter, so fewer chance matches get through.
- **Smaller reports.** Rebuilt files no longer use disk space for pages that were missing from RAM, on drives that support it.
- **Damage warnings.** The run log says when the dump itself looks damaged. One of the test dumps is, and values from a dump like that can be wrong.
- **Unproven Page Joins.** This artifact is his. It lists items that cross a page edge without proof, so they can be checked by hand without being mixed in with the findings.

One change of mine also went in during the review: account tokens and Bluetooth pairing keys now appear in the report as they were stored. Treat a report that contains them as sensitive.

Thank you, Alexis, for the time and care you put into this.

## Ground rules

A few rules held throughout, because a forensic report has to be defensible:

- **No guessing.** Column names come from the app's own table definitions, recovered from the same memory. A row gets a table's column names only when it fits that table; no column names are made up.
- **Say what is uncertain.** Rows that were cut short, records whose sizes do not add up, and data that crossed a page boundary without proof are flagged in the report.
- **Show the source.** Every row points back to its location in the dump.
- **Cite outside knowledge.** Where an artifact's notes explain what an Android code or setting means, they aim to name the source, such as the Android source code, or say that the meaning was not confirmed.
- **Stay generic.** The parser does not depend on other tools' output, and it is meant to work across phone makers rather than being tuned to one test phone.

## Limits and what's next

Memory analysis gives a snapshot, not a full history. What a dump holds depends on what the phone was doing when it was captured, and fragments can be partial or damaged. Results should be checked against the location each row points to, and against other evidence where possible.

Not every artifact works on every phone yet. Most of them depend on finding the kernel's process list. When it cannot be found, as on one of the test dumps, most artifacts report an error instead of rows. More test dumps from other phones would help the most, so if you have a RAM extraction and can test the modules, that feedback is welcome as an issue on the [ALEAPP GitHub repository](https://github.com/abrignoni/ALEAPP/issues).

## For the technically curious

### Finding the kernel without symbols

A RAM dump comes with no symbol table, so the parser cannot look up where the kernel keeps its structures. It works them out from the dump instead. It starts from `kthreadd`, the kernel thread that always has process ID 2, which it finds by name. From there it tests candidate offsets inside the kernel's process structure (`task_struct`) against what each field must hold: the process ID, the link to the next process, the parent, the user ID, the start time and the open files.

Walking the process list also settles how the dump is laid out. RAM on these phones can be split into banks, so the parser tries several known bank layouts and keeps the one under which the process list walks the furthest.

### Reading a process's own memory

Each process has its own page tables, reached from its memory descriptor (`mm_struct`). The parser follows them (arm64, 4 KiB pages, 3 or 4 levels) to read memory the way that process saw it. That is how it reads command lines, and how it reaches log messages kept in the memory of `logd`, Android's log service. A page that is not in the dump cannot be read, and the parser does not guess at it.

### Reading swapped-out pages

When Android swaps a page out to zram, the process's page table holds a swap entry instead of the page's address. The parser finds the zram device in the dump, again without symbols, and uses that entry to look up the compressed copy. It reads zstd, LZ4 and LZO-RLE blocks. A page is accepted only when the stored block starts with its own handle and decompresses to exactly 4,096 bytes.

Some pages are still not read: those zram stored uncompressed, those stored as one repeated value, and those whose compressed block runs on into another page.

### Three ways to recover database rows

1. **From the page cache.** The kernel keeps recently used file pages in RAM, each tagged with its position in the file. Putting those pages back in order rebuilds the file. Missing pages become holes, which are counted. The rows of a rebuilt database come with its own table and column names. Its write-ahead log (`-wal`), which holds the newest changes, is applied only when every needed page of that log was in RAM.
2. **From loose pages.** SQLite database pages also turn up elsewhere in memory, outside any known file. Those rows are matched against the table definitions (`CREATE TABLE` statements) found in the same dump. A row is matched only to tables with the same number of columns whose declared types fit every value. This is the parser's own matching test, not a SQLite rule. SQLite lets most tables store values that do not fit the declared type, so a valid row can be missed.
3. **From single records.** Sometimes only a record survives, not its whole page. The parser searches memory for records that fit the layout of a known table. These can be chance matches, so the report says when a row was found this way.

In the artifacts built from app databases, the **Source** column says which of these a row came from, and marks rows from an older or uncommitted part of the write-ahead log.

### When a record crosses a page edge

Two pages that sit side by side in a dump often belong to completely different apps. So a record, log entry or picture that runs from one page into the next is only treated as one piece when something supports it:

- the two pages are consecutive pages of the same cached file;
- a process's page tables map them one after the other in the same memory area (on kernels before 6.1, where those areas can be walked);
- the same content was also found whole somewhere else in the dump; or
- for a PNG picture, the file's own checksums cover every unproven edge.

When a record is cut off at the end of a known file's page, the parser also looks up that file's next page and reads on from there. It does this only inside a single database page, and the report says when it happened.

Anything else that crosses a page edge is kept out of the main artifacts. **Memory - Unproven Page Joins** lists those items as leads to check by hand, not as findings.

### Logs and settings

- **Logs.** `logd` keeps recent log entries in memory. The parser finds the entries by their structure (user ID, process ID, thread ID, timestamp and message length). In older versions of `logd` the message text is stored elsewhere and is read through `logd`'s own page tables. In the newer format the text follows the entry directly.
- **Settings.** Apps commonly keep their settings in XML files under `shared_prefs/`. The parser reads those, and it also decodes Android's binary XML format (ABX). Number values that look like dates get a UTC reading in a separate column. That reading is marked as a reading, not proof that the value is a time.

## Sources

- [ALEAPP pull request #2489: Android Memory artifacts](https://github.com/abrignoni/ALEAPP/pull/2489)

MSAB:

- [Introducing XRY 10.9](https://www.msab.com/updates/introducing-xry-10-9/)
- [Capturing RAM in Android systems simplified](https://www.msab.com/blog/capturing-ram-in-android-systems-simplified/)

Follow-up pull requests by Alexis Brignoni:

- [#2526: records cut at a page edge](https://github.com/abrignoni/ALEAPP/pull/2526)
- [#2528](https://github.com/abrignoni/ALEAPP/pull/2528) and [#2534](https://github.com/abrignoni/ALEAPP/pull/2534): pages swapped out to zram
- [#2532: RAM dump input type](https://github.com/abrignoni/ALEAPP/pull/2532)
- [#2536](https://github.com/abrignoni/ALEAPP/pull/2536) and [#2543](https://github.com/abrignoni/ALEAPP/pull/2543): smaller rebuilt files
