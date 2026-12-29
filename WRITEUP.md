# Write-up

## My documents and who the assistant is for

I used 14 of my own documents about SharePoint, Power Platform and Microsoft 365: a
Power Platform governance and best-practices guide, a doc template for Power Platform
solutions, the CoE Starter Kit prerequisites, a runbook for a credential-tracking app I
built, a guide on choosing canvas vs model-driven apps, notes on PnP Modern Search
limits, guides for a PCF control and an SPFx web part I built, and three
SharePoint/PowerShell scripts with a guide for each. Instead of digging through folders or asking me every time, they can
ask things like "where do I keep API keys?" or "what properties does the GlowText
control have?" and get an answer with the page it came from.

## Why my chunks are this size

I raised chunk_size from 500 to 800 because 500-character chunks cut headings off their
tables and lists, so search found the right page but not the chunk with the answer.

## How it scores

My best version is "chunk 800, w=0.3":

- recall 1.00: the search finds every page that has the answer.
- precision 0.48: about half of the chunks it brings back are the right ones, so the
  model still reads some extra text.
- phrase_match 0.79: 11 of 14 answers have the exact phrase I expected. The other three
  are right but worded differently.
- declined_correctly 1.00: when my documents don't have the answer (vacation days), it
  says so and doesn't make something up.
- supported 1.00: the judge found every answer backed by the passages.
- answers_question 1.00: every answer responds to what was asked.

I scored this run by hand: 14 correct, 1 wrong. The judge agreed with me on 13 of 14
answers (93%).

## Which version is better, and why

I compared "new-knowledge-base" (hybrid search with equal weights, chunks of 500) with
"chunk 800, w=0.3". "chunk 800, w=0.3" is better on every score:

| | new-knowledge-base | meaning only | hybrid weighted w=0.3 | chunk 800, w=0.3 |
|---|---|---|---|---|
| recall | 0.75* | 0.82 | 0.96 | 1.00 |
| precision | 0.38 | 0.43 | 0.45 | 0.48 |
| phrase_match | 0.64 | 0.71 | 0.71 | 0.79 |
| answers_question | 0.86 | 0.93 | 0.93 | 1.00 |
| tokens | 28,894 | 28,297 | 28,678 | 36,244 |

\*0.82 with the sources I fixed for q09 after that run.

Two things caused it. First, after I added the new documents, words like "canvas",
"app" and "flow" were everywhere, so keyword search ranked the right chunk 13th to 15th
for q02 and q03 and pushed it out of the top 4. Search by meaning alone fixed those two
but lost q07, which needs the exact words "Change History". So I kept both and made
keyword search count 0.3 as much as meaning (keyword_weight in settings.toml). Second,
bigger chunks kept the GlowText properties heading with its table, and the sharing-link
steps with their heading. The cost is about 25% more tokens. I picked both settings on
the same 15 questions I score with, so the real scores are probably a bit lower.

## Where it still fails

- q06 (what sections the solution documentation should have): the search missed it.
  The list is split over three chunks and the one with sections 3 to 6 didn't come
  back, so the answer gave only 5 of 9 sections. The judge marked it correct, which is
  where it disagreed with me. It only sees the passages search returned, so it can't
  tell that something is missing.
- q13 (GlowText properties): the search missed the chunk with the property table. Recall
  still says 1.00 because another chunk from the same page came back, so the answer got
  the five properties right but shortened the names to "Weight" instead of TextWeight.
  Recall checks pages, not chunks, so it hid this.
- Source links online: the clickable links work when I run the app locally, but on
  Streamlit Community Cloud they return "File not found". A test file without spaces in
  its name opened fine, so the spaces in my file names are the cause. Online, the links
  still show which file and page the answer came from.

## What I would try next

- When a chunk comes back, also give the model the chunk right after it from the same
  document. That should complete split lists like q06 and the property table in q13.
- Write five new questions I didn't use for tuning and run them, to see if
  keyword_weight 0.3 and chunk size 800 hold up on questions they weren't picked for.
