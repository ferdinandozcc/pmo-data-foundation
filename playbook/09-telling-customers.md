# Telling customers before they find out

When a release slips, the insurers whose go-live depends on it should hear it from us, early, with a plan. Hearing it late, or from someone else, costs more trust than the slip itself.

**When.** The same week the forum decides what to do about a slipping release. If the go-live moves, the note gives the new date and asks to agree options. If the decision protects the go-live, the note still goes out, because the insurer may already have heard something.

**What the note says.** What we found, what we decided, what it means for their go-live, when we look again, and who they'll hear from if it changes. It never shares internal odds or the names of internal work.

**How it's made.** `python notes.py D1` drafts one note per insurer from the decision log and its memo. Every date comes from the data, and CI checks each note like a steering pack. Below each note is a line for the account owner only, with the margin to the go-live. A margin under two weeks is called thin, the insurer is told it will hear again after the review, and it goes into the RAID log.

**Who approves.** The account owner, in a pull request, before anything is sent. Then the decision log's action is closed with the date it was sent.
