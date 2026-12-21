---
title: Reading Android RAM with ALEAPP
date: 2026-12-21
author: charpy4n6
tags: [ALEAPP, Android, memory, RAM, artifacts, research]
excerpt: ALEAPP can now parse an Android RAM dump! Here is what is in memory, what the 118 new Android Memory artifacts pull out of it, and what still needs testing.
---

# Reading Android RAM with ALEAPP

A RAM dump is one very large file with no folders and no file names. You can't browse to a database, because there is nothing to browse. The messages, call logs and app settings can still be in there. You just have to hunt for them.

ALEAPP can now do that hunting! There is a new set of **Android Memory** artifacts that parse a full Android RAM dump and report what they find. Memory holds what the phone was doing when it was captured, and some of that never makes it to storage or is already gone from storage by the time we get the phone.

The released version is a joint effort. I wrote the original parser and the first set of artifacts, opened a pull request, and figured the hard part was over. Then **Alexis Brignoni**, who leads the LEAPPs project, said he'd take a look. Fifty-seven commits later, he was done looking. The artifacts are now more accurate, more careful about what they claim, and able to read more of the dump. My original code is doing fine and has asked for some privacy.

## What is in memory

Storage keeps files when the power is off. Memory (RAM) holds what the phone is working on right now, and it is lost when the phone loses power.

When the device user opens a message thread, the database pages behind that thread are read into RAM. Log lines and app settings end up there too. Memory is reused constantly, so a dump contains current data mixed with older fragments that have not been overwritten yet.

The Pixel 7 dump I used is about 8.4 GB. In a file system extraction, ALEAPP is handed named databases and files. In a RAM dump it gets raw pages, and the artifacts have to find the records and put them back together. The difference is seen below.

![A file system extraction gives ALEAPP named folders and files; a RAM dump gives it one large file of unlabeled memory pages](/blog/images/2026-12-21-android-memory-aleapp/storage-vs-memory.svg)

*Figure 1: What ALEAPP receives from a file system extraction compared with a RAM dump*

## Getting a RAM dump

MSAB's XRY has the capability to extract memory from some devices. Since version 10.9 there is [a filter that lists the device profiles with RAM extraction support](https://www.msab.com/updates/introducing-xry-10-9/). MSAB also has a blog on [ways to capture RAM from Android phones](https://www.msab.com/blog/capturing-ram-in-android-systems-simplified/), including Samsung's upload mode.

Once you have the dump, point ALEAPP at it:

- **In the ALEAPP window:** select the file. ALEAPP recognizes that it is a RAM dump.
- **On the command line:** use `-t ram`.

ALEAPP reads the dump where it sits, through a link, instead of copying it into the report first. If your computer does not allow the link, ALEAPP copies the file and says so in the run log.

## What was tested

I developed the modules with dumps from three Samsung phones: a Galaxy S10, S20 and S21 Ultra. I also tried a Google Pixel 7 dump during development, because Samsung and Pixel phones lay out memory differently.

The notes in the released artifacts list Samsung Android 9 and 13 as the versions they were run on. If your dump is from anything else, treat the results as untested and check them.

## What ALEAPP can parse from memory

There are 118 Android Memory artifacts. They fall into the following groups:

| Group | Examples | Where it comes from in memory |
| --- | --- | --- |
| App data | SMS, Google Messages, WhatsApp, call log, contacts, Gmail, Google Photos, MediaStore | Database pages that were loaded into RAM, matched to the app's known tables |
| Accounts and security | Account tokens, cookies, Play Protect, SIM details | Database pages and settings |
| System activity | Android logs, Activity Manager events, boot records, downloads, installed apps | Log records and system files held in memory |
| Settings | System properties, app preference files | Text and binary XML settings found in memory |
| Kernel view | Running processes, the kernel log | The Linux kernel's own structures |
| Media | Pictures and videos found in memory | Media files carved from memory pages |

Every row includes the offset in the dump where it was found. Go to that offset and look!

There are two exceptions. Anything read back from zram is compressed in the dump, and a record that was put back together from more than one page won't all be in one place. If you don't see the whole record at the offset, that alone does not make the row wrong.

If a record in the report is damaged or cut short, the report says so. It does not fill in the gap.

Don't expect every artifact to have results. What you get depends on the phone and what it was doing when the memory was captured, and several of the artifacts are for apps found only on Samsung phones.

Account tokens and Bluetooth pairing keys are shown in the report exactly as they were stored. Keep that in mind before you share a report with anyone.

## How the artifacts were built

This started as a standalone Python parser for Android RAM dumps. I then moved it into ALEAPP as its own set of modules. The process is seen below.

![The five stages from a RAM dump to an ALEAPP report: map the memory, find known data, match records to the app, report in ALEAPP, then test and review](/blog/images/2026-12-21-android-memory-aleapp/dump-to-report.svg)

*Figure 2: How a RAM dump becomes rows in an ALEAPP report*

1. **Map the memory.** The parser finds the page tables, which are the map the phone uses to translate memory addresses. With that map, scattered pages can be put back in the order a process saw them.
2. **Find known data.** The parser looks for SQLite database pages, Android log records, settings files, images and kernel records by their structure. It does not rely on plain keyword searches.
3. **Match the records to an app.** A database page in memory does not come with a file name. The parser compares the rows to the table layouts of known apps and only labels a row when the layout fits.
4. **Report it in ALEAPP.** The rows go to the normal ALEAPP HTML and LAVA reports.
5. **Test it.** I ran changes against real dumps and checked the rows in the report. There are also automated tests, so a later change does not quietly break something that worked.
6. **Review it.** The modules went to ALEAPP as [pull request #2489](https://github.com/abrignoni/ALEAPP/pull/2489), which was merged on December 15, 2026.

Steps 3 and 5 were a lot of the work. Pages are partly overwritten, table definitions are damaged and dates can be corrupted. Each round of testing turned up rows the parser was too strict to keep, or rows it was a little too excited to label.

## What Alexis added

57 of the 62 commits in that pull request belong to Alexis. After he merged it, he opened six more pull requests. His additions include the following:

- **Swapped-out memory:** Android compresses pages it is not using and keeps them in a part of RAM called zram. ALEAPP can now read many of those pages back for process command lines and log messages.
- **Records that cross a page edge:** A record cut off at the end of a page can be finished from the next page of the same file, even when that page is somewhere else in the dump.
- **Stricter joins:** Details from two tables, such as a WhatsApp message and its chat, are only combined when both come from the same known database. The same row in two users' databases stays two rows.
- **Fewer false positives:** Checks for impossible lengths and cut-off values are stricter, so fewer chance matches get through.
- **Smaller reports:** Rebuilt files do not use disk space for pages that were missing from RAM, on drives that support it.
- **Damage warnings:** The run log says when the dump itself looks damaged. One of the test dumps is, and values from a dump like that can be wrong.
- **Memory - Unproven Page Joins:** This artifact lists items that cross a page edge with no proof that the two pages belong together. They are leads to check by hand, not findings.

Thank you, Alexis! These artifacts are so much better because of the time you put into them.

## Before it goes in your report

- **Column names are not made up.** They come from the app's own table definitions, found in the same dump. A row that fits no known table is not given column names.
- **Read the notes for each artifact.** They explain what the values mean and where that information came from. If a meaning was not confirmed, the notes aim to say so.
- **A missing record does not mean it never existed.** Memory is a snapshot, not a full history.
- **Verify it.** Check the row at its offset in the dump (keeping those two exceptions in mind), and compare it with other evidence when you can. The testing is still on you.

## What still needs work

Most of the artifacts depend on finding the kernel's process list. When it can't be found, as with one of the test dumps, most artifacts report an error instead of rows.

More dumps from more phones would help the most. If you have a RAM extraction and can test the modules, please open an issue on the [ALEAPP GitHub repository](https://github.com/abrignoni/ALEAPP/issues) and let us know what worked and what didn't!

## For the technically curious

This is how it works under the hood. If you only came for the artifacts, you can stop here with a clear conscience.

### Finding the kernel without symbols

A RAM dump does not come with a symbol table, so nothing tells the parser where the kernel keeps its structures. It has to work that out from the dump.

It starts by finding `kthreadd` by name. This kernel thread always has process ID 2. From there, the parser tests possible offsets in the kernel's process structure (`task_struct`) until each field holds what it should: the process ID, the link to the next process, the parent, the user ID, the start time and the open files.

RAM on these phones can also be split into banks. The parser tries several known bank layouts and keeps the one that lets it walk the process list the furthest.

### Reading a process's own memory

Each process has its own page tables, reached from its memory descriptor (`mm_struct`). The parser follows them (arm64, 4 KiB pages, 3 or 4 levels) to read memory the way that process saw it. This is how it gets command lines, and log messages held in the memory of `logd`, Android's log service.

If a page is not in the dump, it can't be read. The parser does not guess at it.

### Reading swapped-out pages

When Android swaps a page out to zram, the process's page table holds a swap entry instead of an address. The parser finds the zram device in the dump and uses that entry to look up the compressed copy. It reads zstd, LZ4 and LZO-RLE blocks.

A page is only accepted when the stored block starts with its own handle and decompresses to exactly 4,096 bytes.

The following pages are still not read:

- Pages zram stored uncompressed
- Pages stored as one repeated value
- Pages whose compressed block runs on into another page

### Three ways to recover database rows

1. **From the page cache.** The kernel keeps recently used file pages in RAM, each tagged with its position in the file. Put them back in order and you have the file, with holes for the missing pages. The holes are counted. These rows come with the database's own table and column names. The write-ahead log (`-wal`) is only applied when every needed page of it was in RAM.
2. **From loose pages.** SQLite pages also turn up outside any known file. Those rows are compared with the `CREATE TABLE` statements found in the same dump. A row is matched only to tables with the same number of columns whose declared types fit every value. This is the parser's own test, not a SQLite rule. SQLite lets most tables store values that do not fit the declared type, so a valid row can be missed.
3. **From single records.** Sometimes only the record survives and not the whole page. The parser searches for records that fit the layout of a known table. These can be chance matches, so the report says when a row was found this way.

In the artifacts built from app databases, the **Source** column tells you which of these a row came from. It also marks rows from an older or uncommitted part of the write-ahead log.

### When a record crosses a page edge

Two pages sitting side by side in a dump often belong to completely different apps. An item that runs from one page into the next is only treated as one piece when one of the following is true:

- The two pages are consecutive pages of the same cached file
- A process's page tables map them one after the other in the same memory area (on kernels before 6.1, where those areas can be walked)
- The same content was also found whole somewhere else in the dump
- For a PNG, the file's own checksums cover every unproven edge

When a record is cut off at the end of a known file's page, the parser also looks up that file's next page and keeps reading. It only does this inside a single database page, and the report says when it happened.

Everything else that crosses a page edge stays out of the main artifacts. What they would have shown is listed in **Memory - Unproven Page Joins**.

### Logs and settings

- **Logs:** The parser finds `logd` entries by their structure (user ID, process ID, thread ID, timestamp and message length). In older versions of `logd` the message text is stored elsewhere and is read through `logd`'s own page tables. In the newer format the text follows the entry.
- **Settings:** Apps commonly store their settings in XML files under `shared_prefs/`. The parser reads those and also decodes Android's binary XML format (ABX). Numbers that look like dates get a UTC reading in a separate column. It is only a reading, and does not prove the value is a time.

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
