# Data

## FDA warning letters

- Page: https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters
- Terms, from https://www.fda.gov/about-fda/about-website/website-policies: "Unless otherwise noted, the contents of the FDA website (www.fda.gov) - both text and graphics - are not copyrighted. They are in the public domain and may be republished, reprinted and otherwise used freely by anyone without the need to obtain permission from FDA." (The dash is shortened here.) FDA prefers links to copies, and asks that copies show their date and a link.
- Fetched 2026-12-31 with `scripts/list_letters.py` and `scripts/fetch_letters.py`: the newest 200 letters that match "Finished Pharmaceuticals", then those from CDER with "CGMP" and "Pharmaceutical" in the subject. One request every 30 seconds, as the site's robots.txt asks, with a generic client name.
- In this repo: no letters. Only summary results and short quotes (up to 330 characters) with the date and a link to each letter. Addresses, phone numbers, mailboxes and names of people are left out. The address of a letter on fda.gov contains the firm's name.

## FDA draft guidance

- "Responding to FDA Form 483 Observations at the Conclusion of a Drug CGMP Inspection", draft, March 2026: https://www.fda.gov/media/191427/download. Notice: https://www.federalregister.gov/documents/2026/03/09/2026-04578/responding-to-fda-form-483-observations-at-the-conclusion-of-a-drug-cgmp-inspection-draft-guidance. Opened 2026-12-31. Same FDA terms.
- In this repo: five short quotes and the 15 business day recommendation in our words. It is a draft and not binding.

## Made up

The six example findings on the demo page, and the letter in `tests/test_capafinder.py`.
