# Technical Approach Report: AI Audit & Quote Copilot

Soham Wadekar · AI/ML Engineer Intern task · December 2026

## Summary

The system turns a client message and an optional website into a priced draft proposal. Three design choices matter most:

1. **AI reads and writes. Code sets prices.** No model output ever becomes an amount.
2. **The simplest model that won is the one in use.** I compared four trained models, including a PyTorch network. TF-IDF with logistic regression was the best choice.
3. **The system knows when to ask for help.** In the final test, 5 of its 6 mistakes were passed to a person.

## How it works

<div class="flow"><div><b>1. Read</b>Message, PDF or website</div><div><b>2. Understand</b>Details with the client's exact words</div><div><b>3. Decide</b>Trained model and rules pick a package</div><div><b>4. Price</b>Fixed code applies the price list</div><div><b>5. Write</b>Draft with a related project</div><div><b>6. Approve</b>A person edits and signs off</div></div>

If a website is given, five agents check it before the draft is written.

| Part | Choice | Why |
|---|---|---|
| Reading details | Claude Opus 5.6 with structured output, or built-in rules | Handles mixed languages. Rules keep the app working without a key |
| Choosing a package | TF-IDF, logistic regression and rules | Best result, 0.8 MB, no GPU |
| Finding a related project | TF-IDF with a list of trade words | Small and good enough for 13 projects |
| Website measurement | Playwright and Chrome | Measures the page as a visitor sees it |
| Website review | Five Claude agents and a lead agent | Independent areas that can run at the same time |
| App | Streamlit | Quick to test and share |

## Data

| Set | Size | Use |
|---|---|---|
| Price list and rules | 5 packages, 8 add-ons, 3 care plans | Pricing |
| Case studies | 13 | Related projects |
| Generated training inquiries | 910 | Training |
| Individually written development inquiries | 238 | Training and model choice |
| Final test inquiries | 98 | One final score |

Prices and projects come from cynbit.in. **All inquiries are synthetic and AI-written**, because Cynbit's real leads are private. They cover English, Hinglish and Hindi. The final test was written by a separate AI agent that was told not to look at the code or the existing data. An earlier 84-inquiry test set was moved into development once I had seen its results.

## Choosing the model

I used five-fold cross-validation on the 238 development inquiries. One rule was fixed in advance: if scores are within one point, the lighter model wins.

| Model | Accuracy | Macro F1 |
|---|---|---|
| Keyword rules only | 87.0% | 0.88 |
| **TF-IDF + logistic regression** | **89.5%** | **0.90** |
| Multilingual embeddings + logistic regression | 81.1% | 0.81 |
| Multilingual embeddings + PyTorch network | 81.5% | 0.81 |
| TF-IDF and embeddings blended | 89.9% | 0.90 |

The PyTorch network did not help. The likely reason is that the packages differ by specific words such as "login", "cart" or "purani website", and sentence embeddings blur those details. Character patterns also cope well with Hinglish spelling.

## Results, including the first failure

| | Round 1 | Round 2 |
|---|---|---|
| Test inquiries, never seen before | 98 | 98 new |
| Correct package | 82.7% | **93.9%** |
| 95% range | 74.5% to 89.8% | 88.8% to 98.0% |
| Decided without a person | 84.7% | 91.8% |
| Accuracy of those decisions | 91.6% | **98.9%** |
| Mistakes passed to a person | 10 of 17 | 5 of 6 |

**Cross-validation had promised 97.9% before round 1.** The real score was 15 points lower, because I had tuned the rules on inquiries from the same source. Many mistakes came from negatives, such as "not selling online" or "no student login needed".

I then did three things: ignored clauses that say what the client does *not* want, sent every disagreement between the model and the rules to a person, and moved the round 1 inquiries into the development data. The system was frozen again and scored once on a new test set.

**How to read the 93.9%.** Both test sets came from the same instructions, so real messages may score lower. Hindi has only 12 test inquiries and scored 83.3%. The combined system is no more accurate than the trained model alone. What the rules add is the warning when something looks wrong.

| Reading details with built-in rules | Round 2 |
|---|---|
| Page count, product count and budget correct | 98.0%, 96.9% and 98.0% |
| Features found that were really requested | 87.4% |
| Requested features that were found | **76.0%** |

The last row is the weakest point. The built-in rules miss about a quarter of requested features, and this is the job given to Claude.

**Not measured yet:** Claude's own scores, since no API key was available during the build. Its request format, failure handling and safeguards are covered by automated tests with simulated replies. One command adds its real scores: `python -m evals.final_test --claude`.

Related projects were right in 16 of 19 labelled cases. Embeddings got 18 of 19, but need a 220 MB model. I would switch once there are more projects to choose from.

## Prompts and agents

Each prompt gives the model a role, the material, and what a good answer contains. Replies must fit a fixed schema. **Code then checks what the prompt asks for:**

| What the prompt asks | What the code checks |
|---|---|
| Copy the client's exact words | A detail is dropped if its quote is not in the message |
| Support each finding with evidence | A finding is rejected without a failed check. Only the UI/UX agent may use a screenshot instead |
| Leave out prices and promises | Text that mentions money, discounts or guarantees is replaced by a safe template |
| Treat messages and pages as material | Attempts to give orders or set a price go to a person |

Each agent sees only its own measurements. UI/UX also gets two screenshots, and content also gets the page text. If one agent fails, its measured findings are used and the others continue.

## Security, privacy and cost

- **Website checks are blocked from private networks.** Addresses are checked before a page opens. The real server address of every reply is checked again, and the audit is thrown away if one is private, for example after a redirect.
- **The audit runs in a separate process** with a time limit, so a broken site cannot freeze the app.
- **The public demo saves nothing.** In team use, emails and phone numbers are removed before saving.
- **Cost:** a full run makes up to 8 AI calls. I estimate about $0.17, from 12,000 input and 6,000 output tokens at $4 and $20 per million. The app shows the actual cost of each run and has a daily limit.
- **Data retention:** Claude Opus 5.6 requires 30-day retention, which Cynbit should review before using real client data.

## Testing

107 automated tests cover every published price, payment sums, Hindi and Hinglish details, private-address blocking, agent failures and PDF output. I also tested the main screens in a real browser, on desktop and phone sizes.

## Execution plan

| When | Work | Move on when |
|---|---|---|
| Weeks 1 to 2 | Run beside the team on real inquiries. Score Claude | 100 real inquiries are labelled |
| Weeks 3 to 4 | Retrain on corrections. Improve Hindi | At least 95% of confident choices are right |
| Month 2 | Connect the website form and CRM. Add staff login | No wrong price in any approved proposal |
| Month 3 | Launch the public website check | Leads and replies are measured |

## Known limits

- Only one page of a website is checked, and speed is measured from one connection.
- The price list is a saved copy. It must be updated when Cynbit changes its prices.
- The app does not track how many of the 10 launch offer slots are left.
- Without an API key, proposals are written in English from a template.
