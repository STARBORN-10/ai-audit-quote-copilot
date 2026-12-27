<div class="cover">
<h1>AI Audit &amp; Quote Copilot</h1>
<p>Project report</p>
<p>See your new website, what is wrong with the old one, and what it costs. Built for Cynbit Technologies.</p>
<img src="images/start.png" alt="Start page of the app with two choices: build a new website or upgrade an old one">
<div class="by"><div><b>Soham Wadekar</b><br>AI/ML Engineer Intern task<br>28 December 2026</div><div><b>Live app</b><br><a href="https://ai-audit-quote-copilot-soham-wadekar.streamlit.app/">ai-audit-quote-copilot-soham-wadekar.streamlit.app</a><br><b>Code</b><br><a href="https://github.com/STARBORN-10/ai-audit-quote-copilot">github.com/STARBORN-10/ai-audit-quote-copilot</a></div></div>
</div>

## 1. The project in short

A client who wants a website from Cynbit fills in a form today and waits for a reply. This project gives that client an answer in the same visit: a first homepage design, the faults of their current website, and a price from Cynbit's own price list. A team member checks and approves the proposal.

| | |
|---|---|
| **Who uses it** | Clients who want a website, and the Cynbit team that prepares quotes |
| **What goes in** | A typed, spoken or pasted request in English, Hindi or Hinglish, a PDF brief, or a website link |
| **What comes out** | A homepage design, a website check, a price with reasons, and a proposal as a PDF |
| **Main result** | The right package for **92 of 98** unseen test messages (93.9%) |
| **State** | Working and online. It is a concept, not an official Cynbit product |

This report explains what was built and which tool does which job. The full model results are in the [technical report](https://github.com/STARBORN-10/ai-audit-quote-copilot/blob/main/docs/technical-report.pdf), and the business case is in the [opportunity report](https://github.com/STARBORN-10/ai-audit-quote-copilot/blob/main/docs/opportunity-report.pdf).

## 2. The problem

I read cynbit.in on 26 and 27 December 2026 and looked for work that is repeated, follows clear rules and affects sales. Quote requests fit best:

- The quote form promises to confirm "within 24 business hours", so a person reads every request.
- Prices are already public: five packages, eight add-ons and three care plans.
- Clients may write in Hindi or Hinglish, leave out details, or ask for something unusual.
- I found no instant quote, chatbot or proposal tool on the pages I read.

## 3. What I built

<div class="show"><div>

### Build a new website

The client types what they want, says it, or taps the options. The app fills in the form, draws a homepage for that kind of business and shows the price. All three change as the answers change.

</div>
<figure><img src="images/new-website.png" alt="A typed bakery request has filled in the form, with a bakery homepage and a price of 24,999 rupees"><figcaption>One typed request filled in the business type, online shop, WhatsApp button and budget.</figcaption></figure>
</div>

<div class="show"><div>

### Upgrade an old website

The client pastes a link. The app opens the page on a computer screen and a phone screen, and runs up to 29 checks. Each fault is numbered on a screenshot. The client then sees the old page beside a new design, and what the work costs.

</div>
<figure><img src="images/website-check.png" alt="Website check with numbered problems marked on a screenshot"><figcaption>The numbers in the list match the marks on the page. The shop is fictional and made for this demo.</figcaption></figure>
</div>

<div class="show"><div>

### Answer unusual requests honestly

If someone asks for a "particle morph" or "AR try-on", the app does not guess. It marks each request it finds as in the price, added, to be agreed, or not in the price, and quotes what cynbit.in says about it. The client can also ask questions about the quote.

</div>
<figure><img src="images/requests.png" alt="A particle morph request marked as agree the detail first, with quotes from cynbit.in"><figcaption>Possible, but the detail must be agreed first.</figcaption></figure>
</div>

<div class="show"><div>

### Let the team approve

The Cynbit team can paste a client's message, change the draft and approve it. Until then, every proposal and PDF says "Draft for review".

</div>
<figure><img src="images/proposal.png" alt="Draft proposal beside the approve button and the questions to ask the client"><figcaption>The draft, what to ask the client, and a related Cynbit project.</figcaption></figure>
</div>

## 4. How it works

<figure><img src="images/how-it-works.svg" alt="Request goes to reading, package choice and price. Website goes to measurement and five agents. Both lead to a draft proposal that a person approves"></figure>

**Example.** A client says: "Meri saree ki dukaan hai. Online store chahiye, WhatsApp button ke saath. Budget 30 hazaar hai."

1. **Read.** The app finds a clothing shop, an online store, a WhatsApp button and a budget of ₹30,000.
2. **Choose.** The trained model and the rules both pick the E-commerce Website package.
3. **Price.** Code looks up ₹24,999 in the price list and confirms that it fits the budget.
4. **Check the scope.** The package does not name a WhatsApp button, so the app says to agree on it first.
5. **Design.** The homepage changes to a saree shop with a collection and a WhatsApp button.
6. **Approve.** The team reads the draft, edits it if needed, and signs off.

**The main design rule is that AI reads and writes, and code sets the price.** A model can misread a sentence. It must never be able to invent an amount.

## 5. Technologies, and what each one does

| Technology | What I used it for | Why this one |
|---|---|---|
| **Python 3.12** | All of the main logic | Best support for machine learning and web tools |
| **Streamlit** | The app: pages, forms, tabs and uploads | One language for the whole app, and free hosting |
| **JavaScript and WebGL** | The moving dots on the start page, the before and after slider, and the microphone | Streamlit has no ready parts for these |
| **scikit-learn** | The trained model that picks a package (TF-IDF and logistic regression), and the search for related projects | Most accurate for its size: 0.8 MB, no graphics card |
| **PyTorch and FastEmbed** | A neural network and language embeddings, used only to compare with the model above | To test whether a heavier model is worth it. It was not |
| **Playwright and Chromium** | Opening a website, measuring it and taking screenshots. Also printing PDFs | Sees the page as a visitor does, and prints ₹ and Hindi correctly |
| **Browser speech recognition** | Turning speech into text | Free, no key, and words appear while you speak. Whisper would need a larger server or a paid service |
| **Claude Opus 5.6 (optional)** | Reading messages, reviewing screenshots and writing the draft | Handles mixed languages and pictures. The app works fully without it |
| **Pydantic** | Checking the shape of all data, including AI replies | A wrong reply is caught before it reaches the client |
| **pypdf** | Reading a client's PDF brief | Small and simple |
| **pandas and NumPy** | Test tables and calculations | Standard tools for this work |
| **pytest** | 205 automated tests | Shows at once if a change breaks something |
| **Git and GitHub** | Version history and sharing the code | Cynbit can read every file |
| **Streamlit Community Cloud** | Hosting the live app | Free, and updates itself from GitHub |

## 6. The AI and machine learning part

### Choosing the model

I trained four models and compared them with simple keyword rules on 238 practice messages. One rule was set in advance: if two scores are within one point, the lighter model wins.

<div class="bars"><div><span>Keyword rules only</span><i style="width:87%"></i><b>87.0%</b></div><div class="win"><span>TF-IDF + logistic regression</span><i style="width:89.5%"></i><b>89.5%</b></div><div><span>Embeddings + logistic regression</span><i style="width:81.1%"></i><b>81.1%</b></div><div><span>Embeddings + PyTorch network</span><i style="width:81.5%"></i><b>81.5%</b></div><div><span>TF-IDF and embeddings together</span><i style="width:89.9%"></i><b>89.9%</b></div></div>

TF-IDF counts words and groups of letters, so it notices exact words such as "cart" and "login", and copes with the many spellings of Hinglish. The likely reason the network did worse is that it blurs those details.

### Testing it on new messages

| | First test | Second test |
|---|---|---|
| Messages it had never seen | 98 | 98 new |
| Right package | 82.7% | **93.9%** |
| Right when it decided alone | 91.6% | **98.9%** |
| Mistakes passed to a person | 10 of 17 | 5 of 6 |

The first score was a disappointment, and the most useful result of the project. Many mistakes came from sentences such as "not selling online", which the rules read as a wish to sell online. I fixed that and tested again on completely new messages.

**All messages are synthetic and written by AI**, because Cynbit's real leads are private. Real messages may score lower.

### Five specialist agents

One agent each covers design, search, speed, accessibility and content. Each sees only its own measurements, and a lead agent sorts the results. Without a Claude key, the measured checks do this work by themselves.

## 7. Precautions

| Risk | What stops it |
|---|---|
| A wrong or invented price | Only code sets prices, from the published list |
| A made-up website fault | Every finding needs a failed check or a screenshot as evidence |
| An uncertain answer | If the model and the rules disagree, a person decides |
| A proposal sent by mistake | Every proposal stays a draft until a person approves it |
| Private client details | The public app saves nothing. In team use, emails and phone numbers are removed first |
| A link to a private network | Addresses are checked before and after the page opens |
| A message that gives the AI orders | It is treated as text to read, and goes to a person |
| A broken website or failed AI call | Checks run separately with a time limit, and the built-in rules take over |

## 8. Problems I met, and how I solved them

| Problem | What I did |
|---|---|
| The model scored 97.9% in practice but 82.7% on new messages | Found the cause, handled "not" and "no" properly, and tested again on a new set |
| "Particle morph" was ignored and still quoted at ₹4,999 | Built a verdict for each request, and send unknown words to a person |
| Chrome wrote English words in Hindi script and left out full stops | Wrote a clean-up step that restores words, amounts and sentence breaks |
| Speech is sometimes misheard | The client sees what was heard, can correct it, and has an Undo button |
| A slow website could freeze the app | Moved the website check into its own process with a time limit |
| Clients could speak at the top of the form, but not type | Added a text box that fills in the form in the same way |

## 9. How it was tested

- **205 automated tests** cover every published price, both client paths, Hindi and Hinglish, unusual requests, unsafe links, failures and PDFs.
- **The live app** was tested on 28 December 2026: the start page, a quote, typing, speaking, a check of cynbit.in and a PDF. All worked.
- **Phone and computer sizes** were both checked in Chrome.
- **Speech** was tested with 59 sentences in computer voices through Chrome's real service. After fixes, 10 of the last 13 new sentences were fully right the first time.

## 10. What is not proven yet

- Claude is connected and its safeguards are tested with simulated replies. It has not been scored with real ones, because the account had no credit.
- Speech has not been tested with a group of real people.
- Without Claude, the rules miss about a quarter of requested features (76.0% found).
- A website check covers one page, from one internet connection, so speed results vary.
- Prices are a saved copy from 27 December 2026 and must be updated by hand.

## 11. What I would do next at Cynbit

1. **Weeks 1 to 2:** run it beside the team on real requests and measure how often it is right.
2. **Weeks 3 to 4:** retrain it on the team's corrections, and improve Hindi.
3. **Month 2:** connect it to the website form and the CRM, and add staff login.
4. **Month 3:** offer the free website check on cynbit.in to bring in new clients.

## 12. Run it and read the code

The quickest way is the [live app](https://ai-audit-quote-copilot-soham-wadekar.streamlit.app/). It may need a minute to wake up. To run it on your own computer, you need Python 3.12 and Chrome or Edge:

```
git clone https://github.com/STARBORN-10/ai-audit-quote-copilot
cd ai-audit-quote-copilot
pip install -r requirements.txt
streamlit run app.py
```

| Folder or file | What is inside |
|---|---|
| `app.py`, `views/`, `ui/` | The screens, their styles, and the voice and animation parts |
| `copilot/extract.py`, `speech.py` | Reading typed and spoken requests |
| `copilot/classifier.py` | The trained model, and the decision to ask a person |
| `copilot/pricing.py`, `scope.py` | Prices, and the verdict on each request |
| `copilot/audit/` | Website measurement, checks, agents and link safety |
| `copilot/concept.py` | The homepage designs |
| `copilot/proposal.py`, `document.py` | The proposal and its PDF |
| `copilot/llm.py` | The only place that calls Claude |
| `data/`, `evals/`, `tests/` | Practice messages, model scores and automated tests |

### Credits

Prices, case studies and quotes come from cynbit.in. I built this with help from Claude Code, an AI coding assistant. The start page animation is original code, guided by the MotionSites web design skill.
