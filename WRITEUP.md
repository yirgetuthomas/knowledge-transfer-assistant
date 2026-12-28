# Write-up

## My documents and who the assistant is for

I used 11 of my own work documents: Power Platform best practices, a doc template for
Power Platform solutions, the CoE Starter Kit prerequisites, three SharePoint/PowerShell
scripts, my Databricks GenAI study notes and mock exam, two work story files, and an
Azure AI cert. The assistant is for a new person joining the team. Instead of digging
through folders or asking me every time, they can ask it things like "where do I keep
API keys?" or "how does the sharing link script work?" and get an answer with the page
it came from. I'm starting with IT, but the plan is one folder per department later.

## Why my chunks are this size

I kept chunk_size at 500 because most of my documents are short tips, bullet lists and
small code files, so a small chunk keeps one tip or one block of code together and
the search lands on the exact part that answers the question.

## How it scores

My best version is "baseline top_k 4":

- recall 0.96: the search finds almost every page that has the answer.
- precision 0.45: less than half of the chunks it brings back are the right ones, so
  the model gets some extra noise to read.
- phrase_match 0.93: 13 of 14 answers have the key phrase I expected.
- declined_correctly 1.00: when my documents don't have the answer (vacation days),
  it says so and doesn't make something up.
- supported 0.93: the judge found almost every answer backed by the passages.
- answers_question 0.93: almost every answer actually responds to what was asked.

The judge agreed with my own hand scores on 13 of 14 answers (93%).

## Which version is better, and why

I compared "baseline top_k 4" with "top_k 6". I expected more chunks to help, but top_k 4
was better on almost everything:

| | top_k 4 | top_k 6 |
|---|---|---|
| recall | 0.96 | 0.89 |
| precision | 0.45 | 0.35 |
| phrase_match | 0.93 | 0.86 |
| answers_question | 0.93 | 0.86 |
| tokens | 29,478 | 36,301 |

The extra two chunks were mostly from unrelated files, so precision went down and it
used more tokens for nothing. The bigger surprise was q09 (hide the left navigation).
With top_k 4 the search found the right code file. With top_k 6 that file dropped out
completely and the model said it couldn't find the answer. So changing top_k didn't just
add chunks at the bottom, it changed which chunks made it in. I'm keeping top_k at 4.

## Where it still fails

- q06 (what sections the solution documentation should have): the search missed it. The
  list of sections starts on page 1 and continues on page 2, but only page 1 came back,
  so the model saw half a list and said it couldn't find the answer.
- q14 (steps taken when a SharePoint library was deleted): the answer went wrong. The
  right pages were found, but the answer only gave 3 of the 6 steps. It missed the
  PowerShell scripts, the testing and keeping users informed. The judge still marked it
  correct, which is the one place it disagreed with me. The judge checks that what's
  said is true, not that nothing is missing.
- The judge also isn't fully consistent. For q15 it gave the same kind of correct
  "not in my documents" reply a pass in one run and a fail in the other.

## What I would try next

- Let chunks overlap a little, or try a bigger chunk size for the PDFs. That should keep
  lists like the one in q06 from getting cut between two chunks.
- Tell the judge to also check that the answer is complete, not just true, so it would
  catch answers like q14 that leave steps out.
