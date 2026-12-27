# AI Opportunity Report for Cynbit Technologies

Soham Wadekar · AI/ML Engineer Intern task · December 2026

## Recommendation

**Build an AI Audit & Quote Copilot.** A client can see a first design of their new website, or find out what is wrong with the one they have. Either way they get a proposal at Cynbit's published prices, which a team member approves.

It should come first for three reasons. Cynbit's website quote form currently leads to a manual reply. The prices and rules it needs are already public. And once it works, Cynbit can sell the same tool to its own clients.

A working version comes with this report. On 98 test inquiries it had never seen, it chose the right package **93.9%** of the time. When it was confident enough to decide alone, it was right **98.9%** of the time.

## What Cynbit does today

This is based on cynbit.in, read on 26 and 27 December 2026.

| Area | What the site shows | What it means for AI |
|---|---|---|
| Website packages | Five packages from ₹4,999 to ₹35,000+, eight add-ons and three care plans | Clear rules that software can apply |
| Quote requests | A form with a promise to "confirm slot availability within 24 business hours" | A person reads and scopes every request |
| AI services | Agents, LLM automation and voice agents | A tool Cynbit uses itself is the best sales demo |
| Products | Cynbit Studio, TenantEase and Revio | AI features are already advertised in Studio and Revio |
| Hiring | 20 open roles and the BitElevate internship | High volume, but personal data is involved |

I found no chatbot, instant quote or proposal tool on the pages I read.

## Why speed matters in this market

- **Most companies reply slowly.** Workato sent demo requests to 114 B2B companies. The average email reply took 11 hours and 54 minutes, and nearly 1 in 5 never replied by email [1].
- **The market is large.** India's Udyam portal showed 10.54 crore registered small businesses on 26 December 2026, including those on the Udyam Assist Platform [2]. Some will write in Hindi or Hinglish, so the tool has to understand both.
- **General proposal tools exist, but they don't know Cynbit's rules.** PandaDoc, Proposify and similar products help write and send proposals. They don't choose a Cynbit package from a Hinglish message, or turn website faults into priced work.

## The opportunities compared

| Opportunity | Value to Cynbit | Can it be proven now? | Main risk | Verdict |
|---|---|---|---|---|
| **AI Audit & Quote Copilot** | Faster replies, consistent prices, a new product to sell | Yes. Prices are public | Wrong scope, so a person approves | **Build first** |
| Internship applicant screening | Saves review time across 20 roles | No. It needs private applications | Unfair rejection of candidates | Later, as an assistant only |
| Code review help for BitElevate | Supports the daily pull request reviews | Partly | Overlaps with Studio's advertised AI code evaluation | Second |
| Deeper review analysis for Revio | Shows why ratings fall | Yes, with public reviews | Improves an existing product and opens no new one | Third |
| Late-rent prediction for TenantEase | Helps landlords act early | No. It needs payment history | Unfair treatment of tenants | When data exists |
| Answers from internal project knowledge | Faster onboarding | No. It needs internal documents | Leaking client information | After an access review |

## What it changes

**Today:** a client fills in the form, someone reads it, asks for missing details, picks a package, checks add-ons, writes a proposal and replies.

**With the Copilot:** the client sees a homepage design, a price and any website faults in seconds, or in about a minute with a live website check. The draft and open questions are ready for the team. The team member's job becomes checking and approving.

The value depends on numbers only Cynbit has. As an example, with 40 inquiries a month and 45 minutes of work each, cutting that to 10 minutes would free about 23 hours a month. **These are assumptions, not measurements.** A two-week pilot would replace them with real figures.

## An example on Cynbit's own homepage

The audit ran on cynbit.in on 27 December 2026. The page passed 22 of 28 checks, including all five accessibility checks. It also found useful improvements:

- The main content took 3.4 seconds to appear on a phone-sized screen. Google's target is 2.5 seconds [3].
- 13 of 65 buttons and links were smaller than the 24-pixel minimum in WCAG 2.2 [4]. Some may qualify for its spacing exception.
- There was no WhatsApp chat link, although the packages offer WhatsApp integration to clients.

The speed figure is the median of three loads from one connection. An earlier run the same day gave 4.2 seconds, so treat it as a rough guide. Field data from real visitors would be more reliable.

## Risks and how they are handled

| Risk | Safeguard |
|---|---|
| A wrong price | Prices come from a fixed list in code. The AI never writes an amount |
| A wrong package | When the model and the rules disagree, a person must check |
| Invented website problems | Every finding must point to a failed measurement or a screenshot |
| Someone tricking the system | Messages that try to set a price or give orders go to a person |
| Client privacy | Emails and phone numbers are removed before a decision is saved |

## Suggested next steps

1. **Weeks 1 to 2:** run it beside the current process on real inquiries. Nothing goes to clients automatically.
2. **Weeks 3 to 4:** retrain on the team's corrections. Continue only if at least 95% of its confident choices are right.
3. **Month 2:** connect it to the website form.
4. **Month 3:** put the free website check and design preview on cynbit.in to bring in new leads, then package the tool for other agencies.

## Sources

1. Workato, *B2B Lead Response Times: What We Learned from 114 Companies*, 19 March 2026. workato.com/the-connector/lead-response-time-study
2. Udyam Registration portal, total 10,53,86,927 on 26 December 2026. udyamregistration.gov.in
3. Google, *Web Vitals*. web.dev/articles/vitals
4. W3C, *WCAG 2.2, Target Size (Minimum)*. w3.org/WAI/WCAG22/Understanding/target-size-minimum
5. Cynbit pages: website-development, services, products, bitelevate, careers, case-studies, contact. cynbit.in
