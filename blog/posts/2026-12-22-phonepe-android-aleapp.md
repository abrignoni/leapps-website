---
title: "PhonePe for Android: Decoding Payments, Chats, Notifications and App Events"
date: 2026-12-22
author: Ganesh Savant
tags: [ALEAPP, Android, PhonePe, UPI, payments, India, artifacts, research]
excerpt: PhonePe stores payment data in several places on an Android phone, not only in its transaction table. This post covers where the data is, how to read it, and the nine ALEAPP artifacts that parse it.
---

# PhonePe for Android: Decoding Payments, Chats, Notifications and App Events


## What is UPI?

UPI (Unified Payments Interface) is India's instant payment system. It moves money between bank accounts through a phone app, using a UPI ID, phone number or QR code. It makes up [85% of India's digital payments](https://pib.gov.in/PressReleasePage.aspx?PRID=2257087) and handled [24.72 billion payments](https://www.financeoutlookindia.com/news/upi-transactions-in-november-fall-294-to-2472-billion-npci-data-nwid-9217.html) in November 2026. PhonePe is the most used UPI app, with [about 45% of the volume](https://www.medianama.com/2026/11/223-phonepe-google-pay-upi-share-october-2026/) in October 2026.

People use UPI for shops, bills and sending money to each other, so a UPI app can show who a person paid, when and how much. It is also used in fraud, with [12.64 lakh (1.26 million) incidents](https://eparlib.sansad.in/bitstream/123456789/3018042/1/AU2481_5bIzKk.pdf) reported in 2024-25.

Three terms used in this post:

- **UPI ID:** the address used to pay someone, such as `name@bank`. PhonePe's data also calls it a VPA (Virtual Payment Address).
- **UTR:** the reference number that identifies a payment at the bank.
- **Paise:** 100 paise make 1 rupee (₹).

## Summary

ALEAPP now has nine artifacts for PhonePe (`com.phonepe.app`). They cover transactions, linked bank accounts, chats, saved locations, SMS copies, the user account, notifications and app events.

The main findings:

- **The transaction table is incomplete.** I compared one phone with the account's statement. The table had 18 of the 43 statement rows. Chat payment cards had 7 more.
- **Amounts are stored in paise.** Divide by 100 to get rupees.
- **One payment can take up two or three rows.** Count payments by Global Payment ID.
- **Three data stores look encrypted but are not.** They use base64, a queue file format and protobuf. ALEAPP decodes all three.
- **The SQLiteCrypt databases are encrypted.** They cannot be read from an extraction alone.

## Test data

I used two of my own phones, both in daily use. Phone A was a full file system extraction. For Phone B, I had only the PhonePe app folder.

|  | Phone A | Phone B |
| --- | --- | --- |
| Android version | 16 | 15 |
| PhonePe version | 26.02.27.0 (code 26022705) | 25.09.05.0 (code 25090506) |
| Checked against | Account statement, History screens in the app, raw databases | Raw databases |

I did not keep a log of my actions while using the phones. The meanings in this post come from comparing the stored data with the statement and the app's own screens. The test files submitted to ALEAPP are synthetic and contain none of my data.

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

Transactions are in the `transaction_core` table of `phonepe_core`. Two columns hold JSON: `tstore_data` has the payment details, and `instruments` has the accounts or cards used.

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

### One payment, several rows

On Phone A:

- A bill payment had a `PHONE_RECHARGE` row and a `SENT_PAYMENT` row for the same amount.
- A bill with a fee also had a `PRICING_APPLICABLE` row with the fee details.
- An in-app purchase had a `SENT_PAYMENT` row and an `APP` row with the cart.
- Two `P2P_ENRICHMENT` rows had no amount and did not match any statement row.
- A cashback or refund had its own transaction ID, but its Global Payment ID was that of the original payment. The statement prints only the original ID.

Counting rows gives the wrong number of payments. Group them by Global Payment ID.

### Payment instruments

The instrument type does not tell you the exact payment method. On Phone A, `ACCOUNT` was used for a savings account and also for a credit card linked to UPI. Money received into the bank account was stored as `EXTERNAL_VPA`. For `ACCOUNT`, ALEAPP adds the bank and account type so you can tell them apart.

### History categories

The History screen in PhonePe can be filtered by category and by payment instrument. I opened each filter in the app and matched the payments listed there with the stored codes.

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

These three stores look unreadable in a hex viewer. None of them is encrypted.

### Notifications: base64

`BullhornDatabase` holds the messages PhonePe sends to the app. Each row in `messageDataStore` is JSON, and the message inside it is base64. Decoding it gives more JSON with the notification title, text and time.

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

The event files have no extension and start with a binary header. Their layout matches [QueueFile](https://github.com/square/tape) from Square's open source Tape library: a 16 or 32 byte header, then a list of entries. Each entry is a 4 byte length followed by JSON. I did not confirm that PhonePe uses this library, only that the layout matches.

### Recent transactions: protobuf

`txn_history_initial_batch_store.preferences_pb` is a Jetpack DataStore file, which is protobuf. It holds one string, and that string is a JSON list of recent transactions.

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

The rest of the header is readable, but the page contents are encrypted. The key material on the phone is protected by a master key in the hardware keystore, and that key is not part of an extraction. ALEAPP does not read these databases. On Phone A both were small: `mdb` has 6 pages.

## ALEAPP artifacts

All nine artifacts are in the Finance & Payments category. I checked each row count against a separate count of the raw data. The last three artifacts in this table are not in a release yet and will be in the next one.

| Artifact | What it shows | Phone A | Phone B |
| --- | --- | --- | --- |
| PhonePe Transactions | Payments, refunds, cashbacks and bills | 25 | 60 |
| PhonePe Bank Accounts | Linked accounts and cards, with their UPI IDs | 2 | 5 |
| PhonePe Chat Messages | Chats and payment cards | 28 | 100 |
| PhonePe Locations | Saved coordinates and addresses | 3 | 3 |
| PhonePe SMS Buffer | SMS messages copied by the app | 313 | 558 |
| PhonePe Account | Logged-in user | 2 | 2 |
| PhonePe Transaction History Cache | Copy of recent transactions | 10 | 0 (no file) |
| PhonePe Notifications | Notifications sent to the account | 314 | 131 |
| PhonePe App Events | Events waiting in the queue files | 214 | 96 |

### PhonePe Transactions

Each row shows the time, type, state, category, amount, other party, instruments used, UTR and transaction IDs. For the 18 statement rows found in this table, the statement printed 13 UTRs, and all 13 were in the UTR column.

![PhonePe Transactions table in LAVA with type, state, category and amounts](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-transactions.webp)

*Figure 2: PhonePe Transactions in LAVA. Counterparty names are covered.*

### PhonePe Bank Accounts

Each row shows the account holder, masked number, bank, IFSC, account type and UPI IDs with their creation times. The table does not record when the account was linked to PhonePe.

![PhonePe Bank Accounts table in LAVA with one savings account and one credit card](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-bank-accounts.webp)

*Figure 3: PhonePe Bank Accounts in LAVA. Names, account numbers, banks and UPI IDs are covered.*

### PhonePe Chat Messages

Payments between people appear as cards in a chat. Each card has an amount, a state and a transaction ID. On Phone A, 15 of the 22 cards were for payments that were not in the transaction table.

Payment cards have no text of their own. ALEAPP writes a line such as "Payment card: Rs 250 COMPLETED" so the conversation can be read in LAVA. That line does not come from the app.

![PhonePe Chat Messages in the LAVA conversation view with three payment cards](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-chat-messages.webp)

*Figure 4: PhonePe Chat Messages in the LAVA conversation view. Names and phone numbers are covered.*

### PhonePe Locations

Each row has coordinates, and an address if the app stored one. Phone B had coordinates only. No time is stored, so a row does not show when the phone was at that place.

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

All 10 entries on Phone A were also in the transaction table, with the same payment data. This artifact has five columns that PhonePe Transactions does not, mostly contact names and details. It does not add older payments.

![PhonePe Transaction History Cache table in LAVA](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-transaction-history-cache.webp)

*Figure 8: PhonePe Transaction History Cache in LAVA. Counterparty names are covered.*

### PhonePe Notifications

Each row shows the time sent, title, text, intent (promotional, informational or transactional) and where the notification was to appear. On Phone A, 5 notifications titled "Money Received" named the sender and the amount. Another 2 gave a credit card bill amount and due date.

Messages sent to all PhonePe users are left out. There were 408 of these on Phone A, and the count is written to the log.

A row shows that the app had the message. It does not show that the user saw it.

![PhonePe Notifications table in LAVA with four promotional notifications](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-notifications.webp)

*Figure 9: PhonePe Notifications in LAVA. The rows shown are promotional.*

### PhonePe App Events

Each row shows the event time, type, network and whether the app was in the foreground or background. Phone A had 214 events from 6 to 18 April 2026.

Some events are created when the app reads an SMS, for example when it detects a bill. Across both phones, 48 events had an SMS ID, and 41 of those matched a row in PhonePe SMS Buffer. This lets you find the SMS behind the event.

An event type is a label set by the app. On its own, it does not prove that the user did something.

![PhonePe App Events table in LAVA with event times, app, category and type](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/lava-phonepe-app-events.webp)

*Figure 10: PhonePe App Events in LAVA.*

## Comparison with the statement

I exported the PhonePe statement for the account on Phone A and searched the extraction for each transaction ID. The statement had 43 rows dated before the extraction.

| Where it was found | Statement rows | Transactions | Dates |
| --- | --- | --- | --- |
| Transaction table | 18 | 15 | Feb 2025 to Mar 2026 |
| Chat payment cards only | 7 | 7 | Apr to Dec 2024 |
| Deleted database pages only | 3 | 3 | Sep to Dec 2024 |
| Not confirmed (one cashback) | 1 | Counted above | Sep 2024 |
| Not found | 14 | 12 | May 2024 to Apr 2026 |
| Total | 43 | 37 | Apr 2024 to Apr 2026 |

PhonePe Transactions and PhonePe Chat Messages together report 25 of the 43 rows, or 22 of the 37 transactions. The module does not read deleted pages.

### Rows that share an ID

The statement prints one ID for a payment and for its cashback or refund. Six IDs have two rows each, so the 43 rows are 37 transactions. On the phone, a cashback or refund has its own Transaction ID, and its Global Payment ID links it to the original payment.

Finding an ID does not show that both rows were on the phone. This is how I counted the rows that share one:

- **Transaction table:** three IDs had two rows. Each cashback or refund has its own row in the table, and its amount matches the statement.
- **Chat payment cards:** no shared IDs.
- **Deleted database pages:** one ID had two rows, a bill payment and its cashback. Only the payment was found under that ID, so the table lists the cashback as not confirmed.
- **Not found:** two IDs had two rows. Neither ID was on the phone, so all four rows count as missing.

### Rows that were not found

Of the 14 missing rows, 11 are from May to September 2024. They are older than anything in the transaction table.

The other 3 are from April 2026, a few days before the extraction on 18 April:

- **12 April, two rows:** a credit card bill payment failed with the message "Biller has updated the bill amount". It was refunded in the same minute. The app shows the refund with its own transaction ID and the same UTR. The statement lists both rows under the ID of the payment.
- **16 April, one row:** a credit card bill payment that succeeded.

All three used a bank account that appears in other stored transactions. I do not know why they were missing from the phone.

![PhonePe detail pages for a failed bill payment and its refund, both at 10:51 am on 12 April 2026](https://cdn.jsdelivr.net/gh/abrignoni/leapps-website@main/blog/images/2026-12-22-phonepe-android-aleapp/phonepe-failed-bill-and-refund.webp)

*Figure 11: The failed payment and the refund of 12 April in the app. Personal details are covered.*

## Limitations

- **Group chats and split payments are not tested.** Every chat on both phones had two members, and no payment had more than one sender or receiver.
- **The statement check covers one phone.** Phone B was checked against its raw databases only.
- **Category names may change between app versions.** Codes I could not match are shown as stored.
- **Notifications and events were not compared with user actions.**

If you have PhonePe data with group chats or split payments, I would like to hear what you find. You can reach me on [LinkedIn](https://www.linkedin.com/in/ganeshbs17) or on [GitHub](https://github.com/ganeshbs17).

## Tips for examiners

1. Check PhonePe Chat Messages as well as PhonePe Transactions. Older payments may only be in the chats.
2. Count payments by Global Payment ID, not by row.
3. Use the Amount (INR) column, or divide the stored amount by 100.
4. Look for "Money Received" in PhonePe Notifications. It is a second record of incoming payments.
5. Use the SMS ID in PhonePe App Events to find the related SMS.
6. Do not use PhonePe Locations to place the phone at a certain time.
7. If a payment is missing, get the statement. A missing row does not mean there was no payment.

## Get the module

The PhonePe module was added to ALEAPP in two pull requests:

- **[#2344](https://github.com/abrignoni/ALEAPP/pull/2344)** added Transactions, Bank Accounts, Chat Messages, Locations, SMS Buffer and Account. These are in the current release, v2026.5.1.
- **[#2544](https://github.com/abrignoni/ALEAPP/pull/2544)** added Transaction History Cache, Notifications, App Events and the History Category column in Transactions. It is merged into the main branch and will be in the next release.

To use all nine artifacts before the next release, run ALEAPP from the main branch on [GitHub](https://github.com/abrignoni/ALEAPP).

Thanks to Alexis Brignoni for reviewing both.

## What's next

The next post will cover Paytm, another widely used UPI app in India. Parsers for other Indian apps are also in the pipeline, and I will write about them as they are added to ALEAPP.
