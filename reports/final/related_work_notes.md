# Related work notes (bibliography: `reports/final/references.bib`)

Checked on 2026-12-08. Each entry's metadata was checked against the paper's own record. The
"Checked against" tag names the source. Summaries come from the paper's abstract unless a line
says otherwise. Each line ends with *How it relates to us*. All 36 entries were verified. Nothing
in the .bib is unverified. The few points to watch are marked **Note**.

---

## 1. Meeting corpora and meeting summarization

- **`hu2023meetingbank`**: Hu, Ganter, Deilamsalehy, Dernoncourt, Foroosh, Liu (2023). *MeetingBank: A Benchmark Dataset for Meeting Summarization.* ACL 2023 (Long), pp. 16409–16423.
  Builds a benchmark of city-council meetings from the past decade. Professionally written minutes are split into short passages and aligned with segments of the meeting. Transcripts, summaries, agendas, video links and metadata are released.
  *How it relates to us:* source of our city-council meetings. Its minutes record decisions but not how commitments change.
  Checked against: ACL Anthology.

- **`carletta2005ami`**: Carletta, Ashby, Bourban, et al. (17 authors) (2005). *The AMI Meeting Corpus: A Pre-announcement.* MLMI 2005, LNCS 3869, pp. 28–39, Springer.
  Announces a 100-hour multimodal meeting corpus. Some meetings occur naturally and many are elicited through a four-person design-team scenario. Recordings come from synchronized microphones, cameras, whiteboard and digital pens. Annotations cover transcripts, dialogue acts, named entities, summaries, emotions and some gestures.
  *How it relates to us:* source of our design-team meeting series, where commitments carry across meetings.
  Checked against: Crossref/DOI, Semantic Scholar (DBLP id), Idiap publication page. The abstract was read through the Idiap/EPFL repository summary because Springer blocks automated access.
  **Note:** the workshop was held in July 2005 but Springer printed the volume in Feb 2006. Crossref gives 2006 and DBLP gives 2005. We use 2005, the usual citation, which matches how QMSum and MeetingBank cite it.

- **`zhong2021qmsum`**: Zhong, Yin, Yu, Zaidi, Mutuma, Jha, Awadallah, Celikyilmaz, Liu, Qiu, Radev (2021). *QMSum: A New Benchmark for Query-based Multi-domain Meeting Summarization.* NAACL-HLT 2021, pp. 5905–5921.
  Defines query-based multi-domain meeting summarization and releases 1,808 query–summary pairs over 232 meetings (AMI, ICSI, parliamentary/committee meetings). Evaluates a locate-then-summarize method.
  *How it relates to us:* the distribution through which we got the AMI transcripts. Its locate-then-summarize pipeline is close in spirit to our summarize-then-extract baseline.
  Checked against: ACL Anthology.

- **`rennard2023abstractive`**: Rennard, Shang, Hunter, Vazirgiannis (2023). *Abstractive Meeting Summarization: A Survey.* TACL 11, pp. 861–884.
  Surveys the challenges of abstractive meeting summarization and the datasets, models and evaluation metrics used for it.
  *How it relates to us:* background on meeting summarization. We extract structured records instead of free-text summaries.
  Checked against: ACL Anthology, Crossref.

- **`laskar2023building`**: Laskar, Fu, Chen, Bhushan TN (2023). *Building Real-World Meeting Summarization Systems using Large Language Models: A Practical Perspective.* EMNLP 2023 Industry Track, pp. 343–352.
  Compares GPT-4, GPT-3.5, PaLM-2 and LLaMA-2 on meeting summarization. Weighs performance against cost and privacy, and finds small open models competitive in zero-shot use.
  *How it relates to us:* evidence that prompted LLMs are a reasonable baseline for meeting understanding, which motivates our direct-prompting system.
  Checked against: ACL Anthology.

## 2. Action items and decisions in meetings

- **`gruenstein2005meeting`**: Gruenstein, Niekrasz, Purver (2005). *Meeting Structure Annotation: Data and Tools.* 6th SIGdial Workshop, pp. 117–127.
  Annotates hierarchical topic segmentation and action-item subdialogues on 65 ICSI/ISL meetings. Describes an ontology, a programming interface and an audiovisual annotation toolkit.
  *How it relates to us:* early action-item annotation of meetings. It is flat and has no versions or links across meetings. Its inter-annotator agreement was only κ = 0.36, as reported by Purver et al. (2007), a useful precedent for our ambiguity analysis.
  Checked against: ACL Anthology (abstract from the PDF).

- **`morgan2006automatically`**: Morgan, Chang, Gupta, Brenier (2006). *Automatically Detecting Action Items in Audio Meeting Recordings.* 7th SIGdial Workshop, pp. 96–103.
  Uses a maximum-entropy classifier over lexical, temporal, syntactic, semantic and prosodic features to flag action-item utterances in ICSI meetings. Reaches F = 31.92%. The annotations are imbalanced and have low inter-annotator agreement.
  *How it relates to us:* utterance-level action-item detection. Its low agreement echoes the ambiguity our error analysis separates from system failure.
  Checked against: ACL Anthology (abstract from the PDF).

- **`purver2006detecting`**: Purver, Ehlen, Niekrasz (2006). *Detecting Action Items in Multi-party Meetings: Annotation and Initial Experiments.* MLMI 2006, LNCS 4299, pp. 200–211, Springer.
  First experiments on detecting action items in multi-party meeting transcripts. A flat annotation scheme gives limited accuracy. The authors propose a hierarchical scheme based on the roles utterances play in assigning an action item. Purver et al. (2007, §1) list these roles as task description, timeframe, ownership and agreement.
  *How it relates to us:* the closest precursor of our record fields (owner, action, deadline). It covers single meetings only and has no revision tracking.
  Checked against: Crossref/DOI, Semantic Scholar, SRI publication page. The abstract was read through the SRI summary because Springer blocks automated access.

- **`purver2007detecting`**: Purver, Dowding, Niekrasz, Ehlen, Noorbaloochi, Peters (2007). *Detecting and Summarizing Action Items in Multi-Party Dialogue.* 8th SIGdial Workshop, pp. 18–25.
  Detects the subdialogues where action items are proposed, discussed and committed to, using dialogue structure. Then extracts phrases that summarize the task with a semantic parser.
  *How it relates to us:* two-stage detect-then-describe. Defines action items as public commitments to perform a task, which is close to our firm-commitment force. It also notes that relevant utterances mix "suggestions, commitments, (dis)agreements", the gradation our force field encodes.
  Checked against: ACL Anthology (abstract from the PDF).

- **`fernandez2008modelling`**: Fernández, Frampton, Ehlen, Purver, Peters (2008). *Modelling and Detecting Decisions in Multi-party Dialogue.* 9th SIGdial Workshop, pp. 156–163.
  Detects decision-making subdialogues in AMI meetings with a structured approach that models the roles utterances play in a decision. It beats flat decision detectors and yields finer-grained information for summaries.
  *How it relates to us:* decision detection on AMI, which is closely related to our commitments. Detection happens within one meeting, with no state carried across meetings.
  Checked against: ACL Anthology (abstract from the PDF).

- **`golia2023action`**: Golia, Kalita (2023). *Action-Item-Driven Summarization of Long Meeting Transcripts.* NLPIR 2023 (ACM), pp. 91–98.
  Splits long meetings into topic sections and extracts action items per section with an LLM. Section summaries are recursively combined into an action-item-driven summary. Reports BERTScore 64.98 on AMI.
  *How it relates to us:* LLM-era action items on AMI, but the output is summary text rather than versioned, evidence-linked records.
  Checked against: Crossref/DOI, Semantic Scholar.

## 3. Speech acts and commitments in email and agents

- **`searle1976classification`**: Searle (1976). *A classification of illocutionary acts.* Language in Society 5(1), pp. 1–23.
  Proposes a taxonomy of illocutionary acts based mainly on illocutionary point, direction of fit and expressed psychological state. It yields five classes: representatives, directives, commissives, expressives, declarations.
  *How it relates to us:* commissives give the theoretical basis for treating a commitment as a speech act with graded force.
  Checked against: Crossref/DOI. **Note:** the publisher's abstract is not exposed to automated access, so this summary comes from secondary indexes and the paper's well-known content, not the abstract text.

- **`cohen2004learning`**: Cohen, Carvalho, Mitchell (2004). *Learning to Classify Email into "Speech Acts".* EMNLP 2004, pp. 309–316.
  Classifies email by sender intent using verb–noun "email speech acts" such as propose-meeting, deliver-information and commit. Some classes are detected with high precision. The authors argue this enables task-tracking assistants.
  *How it relates to us:* early commitment and request detection in a different medium (email). Labels are per message, with no record of how a commitment changes.
  Checked against: ACL Anthology (abstract from the PDF).

- **`lampert2010detecting`**: Lampert, Dale, Paris (2010). *Detecting Emails Containing Requests for Action.* NAACL-HLT 2010, pp. 984–992.
  Classifies whether an email contains a request for action. Segmenting messages into functional zones and classifying only the relevant zones raises accuracy to 83.76%.
  *How it relates to us:* request detection, the directive counterpart of commissives. Zoning parallels our choice to read windows rather than whole documents.
  Checked against: ACL Anthology (abstract from the PDF).

- **`lin2018actionable`**: Lin, Kang, Gamon, Khabsa, Awadallah, Pantel (2018). *Actionable Email Intent Modeling with Reparametrized RNNs.* AAAI-18, pp. 4856–4864.
  Annotates workplace emails for the action the recipient will take, which is easier to scale than speech-act labels, and reports good inter-annotator agreement. Proposes reparametrized RNNs that transfer from IRC and Reddit threads.
  *How it relates to us:* actionable intent in written conversation. It labels intent and does not track commitments over time.
  Checked against: AAAI PDF, Crossref/DOI, arXiv 1712.09185. **Note:** the AAAI record lists 4 authors. A footnote in the published paper names Khabsa and Awadallah as omitted co-authors and asks for the corrected list, so the .bib uses all six.

- **`azarbonyad2019domain`**: Azarbonyad, Sim, White (2019). *Domain Adaptation for Commitment Detection in Email.* WSDM 2019, pp. 672–680.
  Shows that commitment detectors for email ("I'll send the report by end of day") degrade across corpora. Uses feature-level, sample-level and autoencoder-based transfer learning to reduce domain bias.
  *How it relates to us:* commitment detection as sentence classification, where we extract structured records. Its domain shift parallels our two meeting genres.
  Checked against: Crossref/DOI, Semantic Scholar.

- **`mukherjee2020smart`**: Mukherjee, Mukherjee, Hasegawa, Hassan Awadallah, White (2020). *Smart To-Do: Automatic Generation of To-Do Items from Emails.* ACL 2020, pp. 8680–8689.
  Introduces a task and dataset for generating to-do items from emails in which the sender promises an action. Uses a two-stage detect-then-generate seq2seq pipeline.
  *How it relates to us:* generates commitment descriptions from promises. It works on single emails and keeps no version history or evidence.
  Checked against: ACL Anthology.

- **`rezazadeh2025collaborative`**: Rezazadeh, Li, Lou, Zhao, Wei, Bao (2025). *Collaborative Memory: Multi-User Memory Sharing in LLM Agents with Dynamic Access Control.* arXiv:2505.18279.
  A memory framework for multi-user, multi-agent LLM systems with private and shared memory tiers. Every memory fragment carries immutable provenance (agents, resources, timestamps), and read/write policies enforce time-varying access control.
  *How it relates to us:* provenance-carrying memory for agents, comparable to our evidence-linked, versioned records.
  Checked against: arXiv API. **Note:** also an ICML 2025 workshop poster (non-archival). Cited as arXiv.

## 4. Dialogue state tracking (design of the incremental tracker)

- **`budzianowski2018multiwoz`**: Budzianowski, Wen, Tseng, Casanueva, Ultes, Ramadan, Gašić (2018). *MultiWOZ: A Large-Scale Multi-Domain Wizard-of-Oz Dataset for Task-Oriented Dialogue Modelling.* EMNLP 2018, pp. 5016–5026.
  Releases about 10k crowd-sourced human–human task-oriented dialogues across domains, with belief-state annotations. Reports baselines for belief tracking, dialogue acts and response generation.
  *How it relates to us:* the standard DST benchmark. Its turn-by-turn belief state is the model for our window-by-window commitment state.
  Checked against: ACL Anthology.

- **`hu2022incontext`**: Hu, Lee, Xie, Yu, Smith, Ostendorf (2022). *In-Context Learning for Few-Shot Dialogue State Tracking.* Findings of EMNLP 2022, pp. 2627–2643.
  IC-DST: a frozen LM decodes the dialogue state from retrieved exemplars, with DST reformulated as text-to-SQL. It beats fine-tuned few-shot and zero-shot methods on MultiWOZ.
  *How it relates to us:* LLM-based state tracking with structured, executable outputs, as in our operations (create/revise/complete/cancel) checked by code.
  Checked against: ACL Anthology.

- **`heck2023chatgpt`**: Heck, Lubis, Ruppik, Vukovic, Feng, Geishauser, Lin, van Niekerk, Gašić (2023). *ChatGPT for Zero-shot Dialogue State Tracking: A Solution or an Opportunity?* ACL 2023 (Short), pp. 936–950.
  Shows ChatGPT reaches state-of-the-art zero-shot DST. Argues that general-purpose models have properties that limit them as replacements for dedicated trackers.
  *How it relates to us:* the direct inspiration for the tracker. The LLM proposes state updates and code keeps the state consistent.
  Checked against: ACL Anthology.

## 5. Long context and memory for LLMs

- **`liu2024lost`**: Liu, Lin, Hewitt, Paranjape, Bevilacqua, Petroni, Liang (2024). *Lost in the Middle: How Language Models Use Long Contexts.* TACL 12, pp. 157–173.
  On multi-document QA and key-value retrieval, accuracy is highest when the relevant information sits at the start or end of the context. It drops sharply in the middle, even for long-context models.
  *How it relates to us:* the reason to expect the whole-document baseline to miss commitments buried mid-transcript, and the motivation for windowed tracking.
  Checked against: ACL Anthology, Crossref.

- **`packer2023memgpt`**: Packer, Wooders, Lin, Fang, Patil, Stoica, Gonzalez (2023). *MemGPT: Towards LLMs as Operating Systems.* arXiv:2310.08560.
  Virtual context management in the style of an operating system: the LLM pages information between context and external memory tiers. Evaluated on document analysis beyond the context window and on multi-session chat.
  *How it relates to us:* external, structured memory outside the context window, as in our SQLite-backed record store.
  Checked against: arXiv API (no archival venue).

- **`wu2025longmemeval`**: Wu, Wang, Yu, Zhang, Chang, Yu (2025). *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory.* ICLR 2025.
  A 500-question benchmark covering five memory abilities, including knowledge updates and temporal reasoning. Commercial assistants and long-context LLMs drop about 30% across sustained interactions. Proposes indexing, retrieval and reading optimizations.
  *How it relates to us:* knowledge updates across sessions correspond to commitment revisions across meetings.
  Checked against: arXiv API (comment "ICLR 2025"), ICLR virtual page, OpenReview id.

## 6. Faithfulness and attribution

- **`maynez2020faithfulness`**: Maynez, Narayan, Bohnet, McDonald (2020). *On Faithfulness and Factuality in Abstractive Summarization.* ACL 2020, pp. 1906–1919.
  A large human study finds that abstractive summarizers hallucinate substantially. Pretrained models are more faithful, and textual-entailment measures correlate with faithfulness better than ROUGE does.
  *How it relates to us:* the motivation for requiring evidence quotes and measuring unsupported evidence.
  Checked against: ACL Anthology.

- **`rashkin2023measuring`**: Rashkin, Nikolaev, Lamm, Aroyo, Collins, Das, Petrov, Tomar, Turc, Reitter (2023). *Measuring Attribution in Natural Language Generation Models.* Computational Linguistics 49(4), pp. 777–840.
  Defines Attributable to Identified Sources (AIS): output must be verifiable against a provided source. Gives a two-stage annotation protocol and validates it on conversational QA, summarization and table-to-text.
  *How it relates to us:* the conceptual basis for our unsupported-evidence rate, which asks whether each record is backed by the transcript.
  Checked against: Crossref/DOI, Semantic Scholar.

- **`gao2023enabling`**: Gao, Yen, Yu, Chen (2023). *Enabling Large Language Models to Generate Text with Citations.* EMNLP 2023, pp. 6465–6488.
  ALCE, a benchmark for LLM answers with citations. It has automatic metrics for fluency, correctness and citation quality, and finds that even the best models lack full citation support about 50% of the time on ELI5.
  *How it relates to us:* automatic checks that generated claims are supported by cited spans, the same idea as our evidence-quote check.
  Checked against: ACL Anthology.

## 7. Structured information extraction with LLMs

- **`xu2024large`**: Xu, Chen, Peng, Zhang, Xu, Zhao, Wu, Zheng, Wang, Chen (2024). *Large language models for generative information extraction: a survey.* Frontiers of Computer Science 18(6), art. 186357.
  Surveys generative-LLM approaches to IE, organized by subtask (NER, RE, event extraction) and by technique. Analyzes current methods and trends.
  *How it relates to us:* positions commitment-record extraction as generative IE with a custom schema.
  Checked against: Crossref/DOI, Semantic Scholar.

## 8. Cross-document event coreference

- **`cybulska2014using`**: Cybulska, Vossen (2014). *Using a sledgehammer to crack a nut? Lexical diversity and event coreference resolution.* LREC 2014, pp. 4545–4552, ELRA.
  Shows that the EventCorefBank (ECB) mostly covers one seminal event per topic, which makes event coreference unrealistically easy. Adds 502 news texts describing other instances of the same event types across ECB's 43 topics, creating the ECB+ corpus for cross-document event coreference.
  *How it relates to us:* linking a later version of a commitment to an earlier one across meetings resembles cross-document event coreference. ECB+'s point that similar but distinct events make linking hard applies to our revision links, where different commitments by the same owner can look alike.
  Checked against: ACL Anthology (L14-1646), BibTeX and abstract.

## 9. Statistics, matching and annotation agreement

- **`cohen1960coefficient`**: Cohen (1960). *A Coefficient of Agreement for Nominal Scales.* Educational and Psychological Measurement 20(1), pp. 37–46.
  Introduces kappa, chance-corrected agreement between two raters on nominal categories.
  *How it relates to us:* the agreement statistic for our field-level labels (force, status).
  Checked against: Crossref/DOI. **Note:** no abstract was accessible (the publisher hides it). The summary reflects the well-known content of the paper.

- **`hripcsak2005agreement`**: Hripcsak, Rothschild (2005). *Agreement, the F-Measure, and Reliability in Information Retrieval.* JAMIA 12(3), pp. 296–298.
  When negative cases are undefined, kappa cannot be computed. The paper shows that average pairwise F-measure equals positive specific agreement, and that kappa approaches it as negatives grow.
  *How it relates to us:* justifies using F1 between annotators as record-level agreement, where there are no countable negatives.
  Checked against: PubMed (authors, abstract), Crossref/DOI. **Note:** Crossref lists only Hripcsak. PubMed and the paper give two authors, which the .bib uses.

- **`artstein2008intercoder`**: Artstein, Poesio (2008). *Inter-Coder Agreement for Computational Linguistics.* Computational Linguistics 34(4), pp. 555–596.
  A survey of agreement coefficients (kappa, pi, alpha), their assumptions and their use in CL annotation tasks. Argues that weighted alpha-like coefficients often fit better and are harder to interpret.
  *How it relates to us:* the reference for how we report and read our agreement numbers.
  Checked against: ACL Anthology, Crossref (the ACL title prefix "Survey Article:" is the article type and was dropped, as Crossref does).

- **`kuhn1955hungarian`**: Kuhn (1955). *The Hungarian method for the assignment problem.* Naval Research Logistics Quarterly 2(1–2), pp. 83–97.
  Gives an algorithm, based on the work of two Hungarian mathematicians (Kőnig, Egerváry), for the optimal one-to-one assignment of persons to jobs.
  *How it relates to us:* the one-to-one matching of predicted to gold records in both of our matchers.
  Checked against: Crossref/DOI. **Note:** the Wiley abstract page refused automated access. The summary reflects the paper's well-known content.

- **`efron1993introduction`**: Efron, Tibshirani (1993). *An Introduction to the Bootstrap.* Chapman & Hall, New York (Monographs on Statistics and Applied Probability 57).
  The standard textbook on bootstrap resampling for standard errors, confidence intervals and hypothesis tests.
  *How it relates to us:* basis for the bootstrap confidence intervals and the paired bootstrap over meetings.
  Checked against: Crossref (Springer DOI and print ISBN 0-412-04231-2), library catalogue records (publisher, series 57). Books have no abstract.

- **`koehn2004statistical`**: Koehn (2004). *Statistical Significance Tests for Machine Translation Evaluation.* EMNLP 2004, pp. 388–395.
  Introduces bootstrap resampling, including the paired comparison of two systems, for significance of BLEU differences. Shows the estimates are accurate even with about 300 test sentences.
  *How it relates to us:* the standard NLP reference for the paired bootstrap we run over meetings.
  Checked against: ACL Anthology (abstract from the PDF).

- **`bergkirkpatrick2012empirical`**: Berg-Kirkpatrick, Burkett, Klein (2012). *An Empirical Investigation of Statistical Significance in NLP.* EMNLP-CoNLL 2012, pp. 995–1005.
  Studies across NLP tasks how paired significance relates to gain size, test-set size and system similarity, and how well i.i.d. significance holds up under domain shift.
  *How it relates to us:* supports our paired bootstrap and the caution about reading significance with only 24 meetings.
  Checked against: ACL Anthology (abstract from the PDF).

---

## Considered but not included

- Dror, Baumer, Shlomov, Reichart (2018), *The Hitchhiker's Guide to Testing Statistical Significance in NLP*, ACL 2018, pp. 1383–1392. Verified on ACL Anthology but left out to keep the list near 35, since Koehn 2004 and Berg-Kirkpatrick et al. 2012 already cover the paired bootstrap. Add it with key `dror2018hitchhiker` if a wider significance-testing citation is wanted.
