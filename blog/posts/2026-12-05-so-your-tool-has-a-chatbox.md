---
title: "So your tool has a chatbox. Now what?"
date: 2026-12-05
author: Alexis Brignoni
tags: [LAVA, AI, LLM, DFIR, opinion, validation]
excerpt: Every digital forensics tool either has an AI-powered chatbox or is about to get one. What should an examiner know before using an answer in a case?
---

# So your tool has a chatbox. Now what?

![A cream paper chat bubble lies on a dark wooden desk over a stack of record sheets. Printed on it: Ask this report. Which stored searches named both Napa and a lodging brand? A window cut through the bubble shows one row of the sheet underneath, highlighted in yellow: 4, Napa Valley Marriott Hotel & Spa. Below the window are a printed Open row 4 button and the words Google Maps Recent Searches. A yellow highlighter with its cap off lies beside the stack.](/blog/images/2026-12-05-so-your-tool-has-a-chatbox/chatbox-hero.webp)

It is true. AI is eating the world. It came for my profession first (programming). Then it came for artists, and [last week it came for mathematicians](https://www.nature.com/articles/d41586-026-03812-7). And now it is coming for you. How do I know? Every digital forensics tool either has an AI-powered chatbox or is about to get one.

I see AI as the industrialization of knowledge work. Efficient and disruptive. Think about the craftsmanship of applied thinking. An examiner spends years learning which question to ask, where to look, and what a record can actually tell us. Now a non-expert with access to this technology can do some of that work. I've [written before about the risks and benefits](https://leapps.org/blog-post?post=2026-10-20-put-ai-in-the-code-not-the-conclusions). Just because the work can be done that way doesn't mean it was done well.

I can hear management already. "The chatbot is in the tool. We pay for the tool. You're required to use the tool." Okay. What should an examiner know before using an answer in a case?

I've been playing with large language models (LLMs) for the last few days. I added an "Ask this report" feature to a test branch of LAVA, our viewer for LEAPP forensic reports. I ran Gemma and several versions of Qwen on my MacBook Pro through LM Studio, which runs models locally. I also tried Claude and Codex, which send requests to cloud providers. I timed the answers and checked which report rows each model found, missed, or included by mistake. For the six-question Gemma test I used an iLEAPP report from the Dexter King iPhone in Cellebrite's 2025 forensic challenge. I left out Unified Logs, which still gave the model 541 artifacts to work with. [Dexter test image](https://github.com/abrignoni/iLEAPP/blob/main/admin/docs/testing/public_corpus_images.md)

## A lack of an answer does not mean there is no answer.

I asked which stored searches named both Napa and a lodging brand. I had checked the report database myself. There were 38 qualifying rows, counting repeated searches stored in separate records. On an early run LAVA called Gemma 530 times and reached its 20-minute limit. I got no answer. Those 38 rows were there the whole time.

Then I got a result that bothered me more. Gemma found 37 of the 38. It had reviewed all four queries in Google Maps Recent Searches, including row 4, "Napa Valley Marriott Hotel & Spa". It still left row 4 out. If the tool tells you it searched Google Maps, what exactly have you learned? In this case I knew the model had read the right field. It had missed an answer anyway.

## The way you ask the question is extremely important.

"Which messages mention a flight number?" sounds specific. I put two messages in a small test report. One said "Board flight BA245 at gate 6". The other said "Flight UA 81 is delayed". On one build Gemma picked up BA245 and missed UA 81 three times in a row. We even showed it the missed message in a search preview. It kept the same rule. A later build found both when they contained the word "flight". Take that word out and Gemma failed to finish all three tries.

What would I ask in a case? If I need an identifier, I'd ask for airline codes with or without a space before the digits, and I'd want to read the surrounding message. If I need evidence of travel plans, I'd ask that question separately. "Vegas in two weeks???" was an actual Dexter message. It answers a question about proposed travel. There's no flight number in it, and it tells me nothing about whether the trip happened.

Location gave me the same problem. An early version answered "Are there coordinates in free text?" with 50 artifacts containing separate latitude and longitude fields. The explanation on the screen even said that coordinates in free text were outside the count. If I ask for a pair typed into a message, I want the message that contains it. Giving me a table full of map coordinates answers a different question.

## What goes to the cloud?

On an early Dexter build I asked which original messages said the sender had a new phone number. I left the app names out. Two SMS rows and one TikTok row qualified. Codex returned all three in 2 minutes 14 seconds. Claude took 65 seconds and returned all three plus a WhatsApp question about a handset. Gemma took 5 minutes 19 seconds and cited none of them. For that question I'd take the cloud results, after reading the rows.

Would I send that same request on a real case? In this branch the provider receives my question and the material LAVA retrieves for it. That can include the words of a message the model eventually leaves out of the answer. The database file stays on my Mac, but some of its contents go to OpenAI or Anthropic when I choose their services. I used public test data. For casework I'd want to know whether I'm authorized to send those contents, what the provider keeps, and what the account pays for repeated calls. I didn't measure a dollar cost for these runs.

## Let me click the answer

Back to Napa. This time LAVA gave me 38 matching rows across five artifacts. In the answer I could see the artifact name, the row number, and the quoted search term. I clicked "Open row 4".

![LAVA's answer listing two Google Maps Recent Searches results: row 2 with the query SpaWell Napa at Napa Valley Marriott, and row 4 with the query Napa Valley Marriott Hotel & Spa, each with its own Open row button](/blog/images/2026-12-05-so-your-tool-has-a-chatbox/01-ask-this-report.png)
*Google Maps Recent Searches in the answer. Rows 2 and 4 are separate stored searches. Each has its own button.*

![The Row 4 details panel in LAVA: rowid 4, a timestamp of 2025-06-19 17:03:31 (+00:00), the query Napa Valley Marriott Hotel & Spa, the hotel's street address as secondary info and address, latitude, longitude, and list position 4](/blog/images/2026-12-05-so-your-tool-has-a-chatbox/02-google-maps-row-4.png)
*The record that opened for row 4. The stored query reads "Napa Valley Marriott Hotel & Spa". The timestamp, address and coordinates are visible in the same record.*

That's what I want from a vendor. Let me get from a claim to the exact record, then far enough back to check how the parser interpreted the original source. These screenshots show the first part, the link to the parsed report row. For this test I checked the row ID and quoted text against the report database. To check the source, I would follow the parser back to the list of recent searches in the Google Maps LocalSuggestions archive. I can report a stored search for that hotel. Placing the phone or its owner at the hotel would take other evidence.

## What rules did the model get?

A parser is the piece of code that turns an app's stored data into report rows. Its description tells you what an artifact contains. A conversation mapping tells LAVA which field holds the message body, who sent it, and which time goes with it, when the parser supplies those details. LAVA already uses that mapping to display a chat. We let Gemma use it to choose what to read.

On the same six questions, Gemma found 76 of 77 reference rows with conversation mappings alone, in 8 minutes 57 seconds. Giving it parser descriptions up front as well produced 69 of 77 in 21 minutes 59 seconds. So we tried mappings first. If Gemma couldn't identify a field, it could consult the descriptions. If it picked some rows from a batch and skipped others, it could use the description for a second look at the skipped rows. It still had to verify each candidate against the stored text.

That's how we got Google Maps row 4 back. Gemma found all 77 reference rows in 9 minutes 45 seconds. It also gave me six rows outside the reference set. One newly included travel message said "the east coast". My question required a named city or state. The citation opened the right message, and I could see exactly why I'd leave it out. If my vendor doesn't expose those rules, I'd ask what the model gets to see and what triggers a second look.

## More computing is not always better and less computing is not always more.

On my M2 Max MacBook Pro with 64 GB of memory, Gemma 26B and Qwen 3.6 35B-A3B each passed the Dexter geolocation check in 10 seconds. Qwen 3.6 27B passed in 142 seconds. For the last plug-in question the same three took 8, 20 and 61 seconds. Those runs spanned two versions of the branch. They're the times I saw on this Mac.

I also tried Qwen 3.8 27B. It found both synthetic flight messages three times out of three. Ask it to find the email addresses and it found the plain address every time. It missed the one written as "ana dot ortiz at example dot org" every time. On a separate test I tried both the 26B and 31B versions of Gemma on flight numbers without the word "flight". The smaller model ran out of steps. The larger one finished and returned zero rows. Which one would you want telling an examiner there was nothing there?

The fact is that you, the examiner, will be at the receiving end of the LLM user process. We need to have our own automated verification and validation procedures in order to focus our efforts on the relevant and timely analysis that is expected from us. The chatbot is there and it will be used more and by more people every day. We have to be comfortable with these technologies and how they should be used in light of their strengths and weaknesses.
