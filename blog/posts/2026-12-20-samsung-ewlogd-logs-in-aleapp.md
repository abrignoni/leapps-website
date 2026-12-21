---
title: "Samsung logs in ALEAPP, starting from Josh Hickman's zero"
date: 2026-12-20
author: Alexis Brignoni
tags: [ALEAPP, Android, Samsung, logs, artifacts, DFIR, open source]
excerpt: Josh Hickman worked out how to read the logs Samsung phones keep in the ewlogd folder. ALEAPP now reads them too. This is the list of the 25 artifacts, and the question each one helps answer.
---

# Samsung logs in ALEAPP, starting from Josh Hickman's zero

![A phone lies flat on a tilted plane over a grid of small crosses, its screen showing rows of app icons. A long strip of paper covered in log lines runs out from under it and ends in a torn edge. One line on the strip is thick and red, and a red leader line from it reads Airplane mode on.](/blog/images/2026-12-20-samsung-ewlogd-logs-in-aleapp/samsung-logs-hero.webp)

Josh Hickman published [Samsung Logs – Starting From Zero](https://thebinaryhick.blog/2026/12/19/samsung-logs-starting-from-zero/) on The Binary Hick this week. Samsung phones can keep weeks of system logs in a folder called `ewlogd`. Josh worked out the file format, wrote a script to read it, and showed what airplane mode, clock changes and unlocks look like in there.

Read his article first. It has the format, the tests and the cautions, so I will not repeat them here.

ALEAPP now reads those logs too. We started from what Josh found, then went through the rest of the entries looking for the ones that answer a question in a case. That came out to 25 artifacts. In the report, each name below starts with "Samsung ewlogd".

## Was someone using the phone?

- **Lock Screen Entries:** rejected and accepted passcodes, fingerprint and face results, and the phone being unlocked.
- **Screen, Power Key, Charger and Boot Events:** screen on and off, power key presses, charger changes and starts of the phone.
- **Screen Touches and Keys:** which app, keyboard or panel started receiving touches or key presses. It does not say what was typed.
- **Motion While Inactive or Idle:** times the phone moved after sitting still.
- **Users Started and Unlocked:** when each Android user on the phone was started and first unlocked.

## What were they doing?

- **Activities Resumed:** the app screen in front, one after another.
- **Activity Launches:** app screens opened, with the link or file passed to them when one was logged.
- **Menu Items Chosen:** the text of the menu item picked, like Send or Delete.
- **Camera Use:** which app used the camera, which side, and for how long.
- **Audio Output Changes:** sound moving between the speaker, the earpiece and Bluetooth.
- **Volume Changes:** the level before and after, and what asked for the change.
- **Foreground Services:** longer tasks an app runs with a notification showing, like calls, navigation or uploads.

## Messages, notifications and contacts

- **Notifications:** posted, updated, alerted, tapped and removed, with the app behind each one.
- **Suggested Replies:** the quick replies the phone offered for a message. The phone wrote them, so they only hint at what the message was about.
- **Contact and Call Log Counts:** how many contacts, calls and messages the phone's contacts and call log held each time a number changed, and how many contacts were in the trash. On one test phone the logs counted 331 text messages in the call log. The database we extracted had 67.

## Apps and settings

- **App Processes Started:** first start, last start and number of starts for each app process.
- **Apps Updated, Removed, Cleared or Closed:** running apps that were stopped because of an update, an uninstall, a data wipe or being closed.
- **App Permissions Granted and Revoked:** which app got or lost access, and to what.
- **Settings Activity:** settings pages opened, Quick Settings tiles tapped, and screen lock types chosen.
- **Backup Activity:** Android backup runs and the apps in them.

## Time, network and the logs themselves

- **Airplane Mode:** when it went on and off.
- **Clock Changes:** when the clock was changed, and what the old clock would have shown.
- **Network Time Checks:** how far off the phone's clock was when it asked a time server.
- **Mobile Network Changes:** moves between network types, like LTE to 5G, with the cell ID.
- **Log Files:** every log file found, with its first and last record. Check this one first, because it tells you what dates you have.

## Before you use it

A log entry shows what the phone recorded. It does not show who did it, and Android does plenty on its own. The logs do not hold everything, so a missing entry does not mean something did not happen. Josh says to go in with specific questions and to back up what you find with other sources. Do that.

You need a full file system extraction. We ran these on ten Samsung extractions. Six had the logs, on Android 11 through 15, and not every one of the six had rows for every artifact.

ALEAPP reports the entries we could explain and leaves the rest out. When you need to search every line, use Josh's script.

The artifacts are in the ALEAPP source code today and will be in the next [release](https://leapps.org/releases#section-aleapp).

Thank you, Josh, for doing the hard part and sharing it.
