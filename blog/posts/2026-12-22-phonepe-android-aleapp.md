---
title: "PhonePe for Android: Decoding Payments, Chats, Notifications and App Events"
date: 2026-12-22
author: Ganesh Savant
tags: [ALEAPP, Android, PhonePe, UPI, payments, India, artifacts, research]
excerpt: PhonePe stores payment data in several places on an Android phone, not only in its transaction table. This post covers where the data is, how to read it, and the nine ALEAPP artifacts that parse it.
---

# PhonePe for Android: Decoding Payments, Chats, Notifications and App Events

## What is UPI?

UPI (Unified Payments Interface) is an instant payment system used across India. It moves money between bank accounts through a phone app, using a UPI ID, phone number or QR code. In the first half of 2026 it made up [86.7% of India's payment transactions](https://newsonair.gov.in/upi-continues-to-dominate-indias-digital-payment-ecosystem-rbi/) by number, and 9.6% by value. It handled [24.72 billion payments](https://inc42.com/buzz/upi-transactions-fall-2-9-mom-to-24-72-bn-in-november/) in November 2026. PhonePe is the most used UPI app, with [about 45% of that volume](https://inc42.com/buzz/navi-gains-upi-market-share-in-november-google-pay-and-paytm-slip/).

People use UPI for shops, bills and sending money to each other, so a UPI app can show who a person paid, when and how much. It is also used in fraud, with [12.64 lakh (1.26 million) incidents](https://eparlib.sansad.in/bitstream/123456789/3018042/1/AU2481_5bIzKk.pdf) reported in the financial year 2024-25.

Five terms used in this post:

- **UPI ID:** the address used to pay someone, such as `name@bank`. PhonePe's data also calls it a VPA (Virtual Payment Address).
- **UTR:** the reference number that identifies a payment at the bank.
- **Paise:** 100 paise make 1 rupee (₹).
- **Global Payment ID:** an ID that PhonePe stores with each transaction row. Rows with the same one belong to the same payment.
- **Payment card:** a message in a PhonePe chat that shows a payment between two people. It is not a bank card.

## Summary

ALEAPP now has nine artifacts for PhonePe (`com.phonepe.app`). They cover transactions, linked bank accounts, chats, saved locations, SMS copies, the user account, notifications and app events.

The main findings:

- **The transaction table is not the full account history.** I compared my old phone (Phone A) with the account's PhonePe statement. The table had all 12 rows from between the PhonePe install and my move to a new phone, but only 6 of the 28 older rows. Chat payment cards had 7 more of the older rows.
- **The app also stores payments from before it was installed.** PhonePe was installed on Phone A in October 2025, after a factory reset, but its transaction table goes back to February 2025 and its chat cards to 2023. So a stored payment may be from before a reset, or from another phone.
- **Amounts are stored in paise.** Divide by 100 to get rupees.
- **One payment can take up two or three rows.** Count payments by Global Payment ID.
- **Three data stores are encoded, not encrypted.** They use base64, a queue file format and protobuf. ALEAPP decodes all three.
- **The SQLiteCrypt databases are encrypted.** I found no usable key for them on Phone A, and ALEAPP does not read them.

## Test data

I used data from two phones with different PhonePe accounts. Phone A is my old phone. I used it from May 2024 to 10 April 2026, and it was factory reset on 12 October 2025. I made a full file system extraction of it on 18 April, with my accounts still on it. Phone B is a private extraction, and I had only the PhonePe app folder.

|  | Phone A | Phone B |
| --- | --- | --- |
| Android version | 16 | 15 |
| PhonePe version | 26.02.27.0 (code 26022705) | 25.09.05.0 (code 25090506) |
| Checked against | Account statement, History screens in the app, raw databases | Raw databases |

I did not keep a log of my actions on Phone A. The meanings in this post come from comparing the stored data with the statement and the app's own screens. The test files submitted to ALEAPP are synthetic and contain no data from either phone.

## Where PhonePe stores its data

All paths are under `/data/data/com.phonepe.app/`.

| Path | Format | Contents |
| --- | --- | --- |
| `databases/phonepe_core` | SQLite | Transactions, bank accounts, UPI IDs, chats, locations, user |
| `databases/inference_data_provider` | SQLite | Copies of SMS messages |
| `databases/accounts_db` | SQLite | Logged-in account |
| `databases/BullhornDatabase` | SQLite with base64 JSON | Notifications, chat copies, sync messages |
| `cache/*event_cache*`, `files/*_uil_data*` | Queue files with JSON | App events |
| `files/datastore/txn_history_*.preferences_pb` | Protobuf with JSON | Copy of recent transactions |
| `databases/mdb` and a database named with a UUID | SQLiteCrypt | Encrypted, not read |

Phone B also had a third encrypted database, `AccountAggregatorDatabase`.

**Collect the `-wal` files.** On Phone A, the only row in `accounts_db` was in its `-wal` file. The main file was 4 KB and did not contain the account.

```text
Size in bytes, Phone A

4587520  databases/BullhornDatabase
524288   databases/BullhornDatabase-wal
4096     databases/accounts_db
131872   databases/accounts_db-wal
81920    databases/inference_data_provider
1030032  databases/inference_data_provider-wal
24576    databases/mdb
37112    databases/mdb-wal
32768    databases/<uuid>
7286784  databases/phonepe_core
0        databases/phonepe_core-wal
262144   files/foxtrot_uil_data_v2
4096     files/dash_uil_data_v2
22911    files/datastore/txn_history_initial_batch_store.preferences_pb
```

## Transactions

Transactions are in the `transaction_core` table of `phonepe_core`. Most of the detail is in two JSON columns: `tstore_data` has the payment details, and `instruments` has the accounts or cards used.

This row is from the synthetic test file, shortened:

```json
{
  "transaction_id": "TSYNTH1",
  "type": "SENT_PAYMENT",
  "state": "COMPLETED",
  "timestamp_created": 1767000000000,
  "tstore_data": {
    "globalPaymentId": "GSYNTH1",
    "to": [
      {"type": "MERCHANT", "fullVpa": "shop@exupi",
       "name": "Example Shop", "amount": 15000}
    ],
    "responseCode": "SUCCESS"
  },
  "instruments": [
    {"type": "ACCOUNT", "accountNumber": "XXXXXXXX0001",
     "utr": "100000000001", "amount": "14000"},
    {"type": "EGV", "programName": "Gift Card", "amount": "1000"}
  ]
}
```

This is a payment of ₹150: ₹140 from a bank account and ₹10 from a gift card.

### Amounts and times

Amounts are in paise, so 15000 means ₹150. All 18 amounts I matched to the statement were correct after dividing by 100. Other apps can differ. Paytm, for example, stores rupees.

Times are Unix epoch milliseconds in UTC. Add 5:30 for Indian time.

On Phone A, 23 of the 25 Transaction IDs also contain the date and time in Indian time, right after the letters. For example, an ID starting with `T260101093000` would mean 1 January 2026, 09:30:00. Each of these times was within 43 seconds of the stored created time.

### One payment, several rows

On Phone A:

- Each of the 3 bill payments had a `PHONE_RECHARGE` row and a `SENT_PAYMENT` row for the same amount. Despite the name, none was a phone recharge.
- A bill with a fee also had a `PRICING_APPLICABLE` row with the fee details.
- An in-app purchase had a `SENT_PAYMENT` row and an `APP` row with the cart.
- Two `P2P_ENRICHMENT` rows had no amount and no Global Payment ID. Each is an extra row for a payment to a person, not a payment of its own. Its `unit_id` column holds that payment's Transaction ID. ALEAPP does not show `unit_id`.
- A cashback or refund had its own transaction ID, but its Global Payment ID was that of the original payment. The statement prints only the original ID.

Counting rows gives the wrong number of payments. Group the rows by Global Payment ID, and look separately at any row that has none. On Phone A, this gave 15 payments from 25 rows. The two `P2P_ENRICHMENT` rows belong to two of those payments.

### Payment instruments

The instrument type does not tell you the exact payment method. On Phone A, `ACCOUNT` was used for a savings account and also for a credit card linked to UPI. For `ACCOUNT`, ALEAPP adds the bank and account type so you can tell them apart.

A person can have UPI IDs from several apps. On both phones, `EXTERNAL_VPA` was used for money received on a UPI ID that the phone's owner had in another app. The PhonePe UPI IDs on these phones ended in `@ybl`, `@ibl` or `@axl`, and those UPI IDs did not. The Phone A statement shows only "Account" for these payments, with no account number. On Phone B, money received on a PhonePe UPI ID was stored as `ACCOUNT`.

### History categories

The History screen in PhonePe can be filtered by category and by payment instrument. I opened each filter in the app and matched the payments listed there with the stored codes. The category names are based on the 10 newest payments, one or two for each name.

| Stored code | Name in the app | Filter |
| --- | --- | --- |
| `CAT_SENT` | Money sent | Category |
| `CAT_RECEIVED` | Money received | Category |
| `CAT_RECHARGE_BILLPAY` | Recharge & bill payments | Category |
| `CAT_MERCHANT` | Merchant payments | Category |
| `CAT_MERCHANT_REFUND` | Refunds | Category |
| `CAT_CASHBACK` | Cashbacks | Category |
| `ACCOUNT` | UPI/Bank account | Instrument |
| `CREDIT_CARD` | Credit card | Instrument |
| `EGV` | Gift cards | Instrument |
| `EXTERNAL_VPA` | External UPI ID | Instrument |

![PhonePe History filters, with the Categories tab on the left and the Instruments tab on the right](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/phonepe-history-filters.webp)

*Figure 1: History filters in PhonePe, Categories and Instruments tabs.*

The category is in the History Category column. The instrument codes are in the Owner Instruments column, as stored.

Two limits apply:

- I took the screenshots about eight months after the extraction and did not record the app version, which was probably newer.
- A category does not mean the row has its own entry in History. A `SENT_PAYMENT` row that belongs to a bill has the category `CAT_MERCHANT`, but the app did not list it under Merchant payments.

## Encoded data

None of these three stores is encrypted, but each needs decoding. In the queue and protobuf files the JSON is plain text, so a keyword search can find it. The base64 messages must be decoded first.

### Notifications: base64

`BullhornDatabase` holds notifications, chat copies and sync messages. Each row in `messageDataStore` is JSON, and the message inside it is base64. A decoded notification is more JSON, with the title, text and time.

From the synthetic test file, shortened:

```text
Stored:   eyJtZXNzYWdlSWQiOiJOLTEiLCJncm91cGluZ0tleSI6Ik4tMSIsInNvdXJj...

Decoded:  {"messageId": "N-1", ...
           "title": "Money Received",
           "message": "Synthetic Payer sent you Rs.10", ...
           "communicationIntent": "TRANSACTIONAL",
           "sentAt": 1765000000000}
```

All 2,004 messages on Phone A decoded this way.

### App events: queue files

The event files have no extension and start with a binary header. Their layout matches [QueueFile](https://github.com/square/tape) from Square's open source Tape library: a 16- or 32-byte header, then the entries. Each entry is a 4-byte length followed by JSON. The header gives the position of the first entry, which may not come right after the header. I did not confirm that PhonePe uses this library, only that the layout matches.

### Recent transactions: protobuf

`txn_history_initial_batch_store.preferences_pb` is a Jetpack DataStore file, which is protobuf. It holds one string, which is JSON with a list of recent transactions.

## Encrypted databases

`mdb`, the UUID-named database and `AccountAggregatorDatabase` use SQLiteCrypt. You can identify them by the first 16 bytes:

```text
databases/mdb
00000000  53 51 4c 69 74 65 63 72 79 70 74 2e 63 6f 6d 21  |SQLitecrypt.com!|
00000010  10 00 02 02 ff 40 20 20 00 00 00 02 00 00 00 06  |.....@  ........|

databases/phonepe_core
00000000  53 51 4c 69 74 65 20 66 6f 72 6d 61 74 20 33 00  |SQLite format 3.|
00000010  10 00 02 02 00 40 20 20 00 00 00 cb 00 00 06 f3  |.....@  ........|
```

The rest of the header is readable, but the page contents are encrypted. I found no usable key for them in the Phone A extraction, and I did not confirm where the app keeps it. ALEAPP does not read these databases. On Phone A both were small, 24 KB and 32 KB.

## ALEAPP artifacts

All nine artifacts are in the Finance & Payments category. I checked each row count against a separate count of the raw data. The last three artifacts in this table are not in a release yet and will be in the next one.

| Artifact | What it shows | Phone A | Phone B |
| --- | --- | --- | --- |
| PhonePe Transactions | Payments, refunds, cashbacks and bills | 25 | 60 |
| PhonePe Bank Accounts | Linked accounts and cards, with their UPI IDs | 2 | 5 |
| PhonePe Chat Messages | Chats and payment cards | 28 | 100 |
| PhonePe Locations | Saved coordinates and addresses | 3 | 3 (placeholders) |
| PhonePe SMS Buffer | SMS messages copied by the app | 313 | 558 |
| PhonePe Account | Logged-in user | 2 | 2 |
| PhonePe Transaction History Cache | Copy of recent transactions | 10 | 0 (no file) |
| PhonePe Notifications | Notifications sent to the account | 314 | 131 |
| PhonePe App Events | Events held in the queue files | 214 | 96 |

### PhonePe Transactions

Each row shows the time, type, state, category, amount, other party, instruments used, UTR and transaction IDs. For the 18 statement rows found in this table, the statement printed 13 UTRs, and all 13 were in the UTR column.

![PhonePe Transactions table in LAVA with type, state, category and amounts](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-transactions.webp)

*Figure 2: PhonePe Transactions in LAVA. Counterparty names are covered.*

### PhonePe Bank Accounts

Each row shows the account holder, masked number, bank, IFSC (bank branch code), account type and UPI IDs with their creation times. The table does not record when the account was linked to PhonePe.

![PhonePe Bank Accounts table in LAVA with one savings account and one credit card](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-bank-accounts.webp)

*Figure 3: PhonePe Bank Accounts in LAVA. Names, account numbers, banks and UPI IDs are covered.*

### PhonePe Chat Messages

Payments between people can appear as cards in a chat. Each card has an amount, a state and a transaction ID. On Phone A, 15 of the 22 cards were not in the transaction table. Of those 15, 7 matched statement rows, 2 had failed, and 6 were payments received in 2023. The statement has no rows before April 2024, so I could not compare those 6 with it.

On Phone B, 66 of the 84 cards were not in the table, and 14 of those had failed. Check the state of each card.

Not every payment between people has a card. On these phones, every payment sent from PhonePe had one, even to a UPI ID on another app. Received payments had one only when the sender used PhonePe. On Phone B, all 34 received payments without a card came from other UPI apps.

Most payment cards have no text of their own. On Phone A none of the 22 had any, and on Phone B 2 of the 84 had a short note. For the others, ALEAPP writes a line such as "Payment card: Rs 50.0 COMPLETED" so the conversation can be read in LAVA. That line does not come from the app.

![PhonePe Chat Messages in the LAVA conversation view with three payment cards](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-chat-messages.webp)

*Figure 4: PhonePe Chat Messages in the LAVA conversation view. Names and phone numbers are covered.*

### PhonePe Locations

On Phone A, each row has coordinates and an address. On Phone B, all 3 rows held 0.0 for latitude and longitude and no address, so they are placeholders and not a place. No time is stored, so a row does not show when the phone was at that place, or if it was there at all.

![PhonePe Locations table in LAVA with three saved locations](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-locations.webp)

*Figure 5: PhonePe Locations in LAVA. Coordinates and addresses are covered.*

### PhonePe SMS Buffer

Each row shows the address, message text and time. The table is not limited to payment messages. On Phone A it held 313 messages from about 29 days, and all of them matched the newest 313 messages in the phone's own SMS database (`mmssms.db`). OTP, delivery, promotional and personal messages were there too. Eight of them were sent from the phone. For a sent message, the Sender Address column shows the recipient, and nothing in the table marks it as sent, so compare with `mmssms.db`. Phone B had a similar mix, but its extraction had no SMS database to compare with. This is a recent set and not the full SMS history. I did not test whether a copy remains after the original SMS is deleted.

![PhonePe SMS Buffer table in LAVA with two AutoPay messages and one OTP message](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-sms-buffer.webp)

*Figure 6: PhonePe SMS Buffer in LAVA. Senders, account details, amounts and the OTP are covered.*

### PhonePe Account

Each row shows the user ID, name, phone number and verification flags. The data comes from `accounts_db` and `phonepe_core`.

![PhonePe Account table in LAVA with two rows](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-account.webp)

*Figure 7: PhonePe Account in LAVA. User IDs, names and phone numbers are covered.*

### PhonePe Transaction History Cache

All 10 entries on Phone A were also in the transaction table, with the same payment data, so it added no older payments. This artifact has five columns that PhonePe Transactions does not, mostly contact names and details.

![PhonePe Transaction History Cache table in LAVA](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-transaction-history-cache.webp)

*Figure 8: PhonePe Transaction History Cache in LAVA. Counterparty names are covered.*

### PhonePe Notifications

Each row shows the time sent, title, text, intent (promotional, informational or transactional) and where the notification was to appear. On Phone A, 5 notifications titled "Money Received" gave the amount and the sender, as a name or a masked number. Another 2 gave a credit card bill amount and due date. Not every incoming payment had a notification. On Phone B, 18 of 41 received payments from the same period had none.

Messages on broadcast topics (stored as `GLOBAL`) are left out. There were 408 of these on Phone A, and the count is written to the log.

A row shows that the app had the message. It does not show that the user saw it.

![PhonePe Notifications table in LAVA with four promotional notifications](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-notifications.webp)

*Figure 9: PhonePe Notifications in LAVA. The rows shown are promotional.*

### PhonePe App Events

Each row shows the event time, type, network and the app state that PhonePe recorded (foreground or background). Phone A had 214 events from 6 to 18 April 2026.

Some events are about an SMS, for example a detected bill. Across both phones, 48 events had an SMS ID, and 41 of those matched a row in PhonePe SMS Buffer. For those, you can read the SMS behind the event.

An event type is a label set by the app. On its own, it does not prove that the user did something. PhonePe was last opened on Phone A on 6 April, but 170 of the 214 events are from after that session. None of them is marked as foreground: 162 are marked as background and 8 have no state.

![PhonePe App Events table in LAVA with event times, app, category and type](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-app-events.webp)

*Figure 10: PhonePe App Events in LAVA.*

## Comparison with the statement

I exported the PhonePe statement for the account on Phone A and searched the app's files on that phone for each transaction ID. The statement had 43 rows dated before the extraction. A payment and its cashback or refund are two rows there with the same ID, and I count them as one transaction.

| Where it was found | Statement rows | Transactions | Dates |
| --- | --- | --- | --- |
| Transaction table | 18 | 15 | Feb 2025 to Mar 2026 |
| Chat payment cards only | 7 | 7 | Apr to Dec 2024 |
| Deleted records only | 4 | 3 | Sep to Dec 2024 |
| Not found | 14 | 12 | May 2024 to Apr 2026 |
| Total | 43 | 37 | Apr 2024 to Apr 2026 |

PhonePe Transactions and PhonePe Chat Messages together report 25 of the 43 rows, or 22 of the 37 transactions. The deleted records were in unused space of `phonepe_core`. Their IDs and some details survived, but no amounts. The module does not read deleted records.

### Before and after the install

PhonePe was installed on Phone A on 12 October 2025, after the reset, and I moved to a new phone on 10 April 2026. These are the same 43 rows, split by those two dates:

| Where it was found | Before the install | After the install | After I changed phones |
| --- | --- | --- | --- |
| Transaction table | 6 | 12 | 0 |
| Chat payment cards only | 7 | 0 | 0 |
| Deleted records only | 4 | 0 | 0 |
| Not found | 11 | 0 | 3 |
| Total | 28 | 12 | 3 |

Every statement row from after the install, until I changed phones, was in the transaction table.

The reset erased the phone, so the older payments were most likely downloaded from PhonePe's servers after the install. I do not know why only some of them were there. Phone B also had payments from before PhonePe was first opened on it.

### Rows that share an ID

The statement prints one ID for a payment and for its cashback or refund. Six IDs have two rows each, so the 43 rows are 37 transactions. In the transaction table, a cashback or refund has its own Transaction ID, and its Global Payment ID links it to the original payment.

Finding an ID does not show that both rows were on the phone. This is how I counted the rows that share one:

- **Transaction table:** three IDs had two rows. Each cashback or refund has its own row in the table, and its amount matches the statement.
- **Chat payment cards:** no shared IDs.
- **Deleted records:** one ID had two rows, a bill payment and its cashback. The payment was found under the shared ID. The cashback record has its own Transaction ID and is marked as a merchant cashback to a gift card. It does not name the shared ID, so I matched it by the time in its own ID, which is the same minute as the statement row.
- **Not found:** two IDs had two rows, one from May 2024 and one from April 2026. I searched all PhonePe files for both IDs, including the Global Payment ID column, chat cards, deleted records and decoded notifications. I also searched for the refund's own ID, and for any ID from the day of the cashback. None were found, so all four rows count as missing.

### Rows that were not found

None of the 14 missing rows is from the time between the install and my new phone.

The 11 rows from May to September 2024 are more than a year older than the install, and older than anything in the transaction table. I also looked for them by amount or time, in case the phone had them under another ID, and found nothing. I started using Phone A in May 2024, so some of these payments may have been made on it before the reset.

The other 3 are from April 2026. I made these payments on my new phone, before I extracted Phone A:

- **12 April, two rows:** a credit card bill payment failed with the message "Biller has updated the bill amount". It was refunded in the same minute. The app shows the refund with its own transaction ID and the same UTR. The statement lists both rows under the ID of the payment.
- **16 April, one row:** a credit card bill payment that succeeded.

Android's usage records (`usagestats`) on Phone A show that PhonePe was last opened there on 6 April. At 10:51 am on 12 April, SMS messages on the new phone said that UPI registration had started on PhonePe and that the bill payment had failed. The failed payment SMS has the same ID as the statement. My PhonePe account was still on Phone A, but nothing there refers to these payments, and its SMS database (`mmssms.db`) has none of these messages.

![PhonePe detail pages for a failed bill payment and its refund, both at 10:51 am on 12 April 2026](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/phonepe-failed-bill-and-refund.webp)

*Figure 11: The failed payment and the refund of 12 April in the app. Personal details are covered.*

## Limitations

- **Group chats and payments with several people are not tested.** Every chat on both phones had two members, and no payment had more than one sender or receiver.
- **The statement check covers one phone.** Phone B was checked against its raw databases only.
- **Category names may change between app versions.** A code without a known name is shown as stored.
- **Notifications and events were not compared with user actions.**

If you have PhonePe data with group chats or payments with several people, I would like to hear what you find. You can reach me on [LinkedIn](https://www.linkedin.com/in/ganeshbs17) or on [GitHub](https://github.com/ganeshbs17).

## Tips for examiners

1. Check PhonePe Chat Messages as well as PhonePe Transactions. Older payments may only be in the chats.
2. Count payments by Global Payment ID, not by row.
3. Use the Amount (INR) column, or divide the stored amount by 100.
4. Look for "Money Received" in PhonePe Notifications. It can be a second record of an incoming payment.
5. Use the SMS ID in PhonePe App Events to find the related SMS.
6. Do not use PhonePe Locations to place the phone at a certain time.
7. If a payment is missing, get the statement. A missing row does not mean there was no payment. It may be from before a reset, or from another phone.
8. Check when PhonePe was installed (`package-restrictions.xml`) and if the phone was reset (`bootstat/factory_reset`). Payments dated before the install were added afterwards, most likely from PhonePe's servers.

## Get the module

The PhonePe module was added to ALEAPP in two pull requests:

- **[#2344](https://github.com/abrignoni/ALEAPP/pull/2344)** added Transactions, Bank Accounts, Chat Messages, Locations, SMS Buffer and Account. These are in the current release, v2026.5.1.
- **[#2544](https://github.com/abrignoni/ALEAPP/pull/2544)** added Transaction History Cache, Notifications, App Events and the History Category column in Transactions. It is merged into the main branch and will be in the next release.

To use all nine artifacts before the next release, run ALEAPP from the main branch on [GitHub](https://github.com/abrignoni/ALEAPP).

Thanks to Alexis Brignoni for reviewing both.

## What's next

The next post will cover Paytm, another widely used UPI app in India. Parsers for other Indian apps are also in the pipeline, and I will write about them as they are added to ALEAPP.
