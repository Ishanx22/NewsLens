# NewsLens interview guide

## Python design

1. **What is the smallest path from text to prediction?** The API validates an Article, chooses a loaded model and passes normalized tokens to a sparse dot product. A sigmoid and an abstention policy produce the response.
2. **Why separate training from serving?** Training requires pandas, scikit-learn and optionally PyTorch. Exporting learned numbers lets the container serve three classifiers without those dependencies.
3. **Why use Counter?** It records only terms that occur in the lead. Even with a 24,000-feature vocabulary, inference visits at most 100 words and 99 adjacent pairs.
4. **What is shared between requests?** Lifespan loads the registry and weight dictionaries once per process. Counts and contributions are new dictionaries for each request. A lock protects mutable monitoring history.
5. **Why use a CLI?** It gives training, metric verification and prediction the same Python modules as automated tests. It also lets an engineer reproduce a score without HTTP.
6. **What does the model version mean?** It is a shortened digest of the ordered serving artifact hashes. The Git revision additionally identifies the code, reports and monitoring logic.
7. **Why avoid pickle?** Deserialization can run code. JSON limits input to data structures, and the startup hash check catches accidental swaps. Provenance still matters.
8. **Which tests would catch a feature regression?** Token fixtures check cleaning and adjacency. A cross-language test compares browser and Python probabilities. Error analysis reruns the default model on the original held-out rows.

## Data and modeling

9. **How are duplicates handled?** Exact normalized leads are removed first. A subsequent greedy pass rejects identical normalized titles and pairs with at least 0.8 word-set Jaccard overlap.
10. **Why index rare tokens?** Similar sets must share a token in their short prefixes under a shared rarity ordering. Posting lists narrow the candidate search before exact intersection and union calculations.
11. **Where can leakage enter cross-validation?** Fitting IDF on the entire corpus exposes validation vocabulary frequencies. Putting the vectorizer inside GridSearchCV's pipeline makes each fold learn its own vocabulary.
12. **What remains after deduplication?** Two articles may describe the same event in different words. A publisher or time holdout would test stronger forms of transfer if balanced sources became available.
13. **Why not resample classes?** The sample is close to balanced at 6,140 versus 5,860. Resampling would change class priors and could complicate calibration.
14. **How does TF-IDF work here?** Raw term counts multiply by smoothed inverse document frequencies. The vector is divided by its Euclidean norm, reducing the effect of repeating an entire passage.
15. **Did bigrams help?** At SVM C=1, mean cross-validation macro F1 rose from 0.9548 to 0.9639. Bigrams preserve limited word order at the cost of a larger candidate vocabulary.
16. **How is logistic regression trained?** It optimizes regularized log loss on the sparse design matrix. The search compares two regularization strengths before a separate sigmoid calibration step.
17. **What does a linear SVM optimize?** LinearSVC penalizes margin violations with squared hinge loss by default and regularizes the weight vector. Its decision function is a signed margin score.
18. **What does C control?** Increasing C assigns more cost to margin violations relative to regularization. The experiment compares 0.25 and 1 with the same fold splits.
19. **How does Naive Bayes use the same scorer?** Subtracting the two class log likelihoods yields a linear sum plus the log prior ratio. Fractional TF-IDF values act as weighted counts.
20. **What does smoothing do?** Alpha adds mass to term counts so an unseen class-term combination does not force a zero likelihood. The grid compares 0.1 and 1.
21. **What makes BERT contextual?** Self-attention mixes information across positions using query-key similarities and weighted values. Each output token can reflect nearby and distant words.
22. **Why a frozen encoder?** Two transformer layers and a fitted logistic head offer a reproducible CPU comparison. Freezing reduces training cost and limits adaptation to the task.
23. **What does the attention mask do?** It prevents padding from contributing as real input. The pooling step also multiplies hidden states by the mask before dividing by the number of active positions.
24. **Why did the transformer trail the SVM?** The frozen representation may blur publisher-specific phrases that the sparse model captures directly. This is a hypothesis. A fine-tuning experiment would test a different setup.

## Evaluation and explanations

25. **Why four splits?** Fit estimates model parameters, calibration maps scores to probabilities, validation chooses thresholds and the deployable model, and test estimates final performance.
26. **How is the threshold selected?** A fixed validation grid maximizes macro F1 with a tie preference near 0.5. The SVM chose 0.42. Abstention is applied separately.
27. **How would you explain precision?** Of 1,180 leads the SVM called fake before abstention, 1,139 had that label. Precision was 96.53%.
28. **How would you explain recall?** The SVM found 1,139 of 1,172 fake-labeled leads. The 33 missed leads are false negatives.
29. **Why report macro F1?** It averages the two class-specific harmonic means equally. Reporting it alongside fake-class F1 reveals asymmetric performance.
30. **How does AUC differ from the confusion matrix?** ROC AUC summarizes ranking across cutoffs. A confusion matrix fixes one threshold and counts specific mistakes.
31. **Why show precision-recall curves?** They show the trade between finding more positives and increasing false alarms. Precision depends strongly on prevalence.
32. **How is confidence calibrated?** A logistic function learns a slope and offset on separate margins. For linear models these parameters are folded into coefficients before export.
33. **What does Brier score measure?** It averages squared differences between probabilities and binary outcomes. The SVM's 0.0215 is the lowest test value among the four models.
34. **What does the bootstrap cover?** Resampling correctness estimates test-sample variability conditional on fitted models. It omits training variance and future publisher shifts.
35. **How are SHAP values computed?** With a zero baseline and fixed TF-IDF coordinates, the linear log-odds game has constant marginal contributions. Each SHAP value is its coefficient times its coordinate.
36. **Why can a highlighted phrase mislead?** Adjacent bigrams overlap, words correlate and the reference is an empty vector. Removing one word changes several coordinates and the normalization.
37. **How do you defend model selection?** The SVM led portable validation utility and has a 1.25 MB artifact. Logistic regression was close, and its higher test precision could matter when false accusations are expensive.
38. **How much does abstention help?** It withheld 42 leads including 24 mistakes. The remaining 50 mistakes among accepted leads show why even high confidence needs caution.
39. **What is the clearest dataset limitation?** A Reuters dateline rule alone scores 99.58%. Even after removal, the model can learn editorial style tied to the dataset construction.
40. **How would you demonstrate a failure live?** Use the Earth and Moon probes. Swapping their roles leaves scores unchanged while adding sensational language reverses the classification.

## Operations

41. **Why use synchronous API handlers?** FastAPI sends ordinary route functions to a thread pool. This keeps synchronous inference away from the event loop, although CPU-bound Python still contends for the GIL.
42. **How is overload controlled?** POST quotas, body and batch ceilings, a 100-token feature cap and a server concurrency limit bound individual work. Production ingress should add global quotas and timeouts.
43. **What does the concurrency benchmark measure?** Eight client threads submit 200 loopback requests through a warm HTTPX pool. P95 reached 13.09 ms, including queueing and HTTP overhead inside each request.
44. **How would you scale beyond one worker?** Measure memory and CPU first. Additional processes can parallelize scoring but duplicate models, rate windows and monitoring state. Aggregate metrics externally.
45. **How does drift detection work?** It compares recent prediction bins with the validation reference by chi-square after pooling sparse neighbors. A shift can reflect traffic changes even if accuracy is stable.
46. **What would enable accuracy monitoring?** Obtain consented, independently adjudicated labels with a sampling plan and link them to versioned predictions. The current privacy design keeps no submitted articles.
47. **How would you roll back?** Deploy the previous trusted commit's container with its matching registry and artifact files. Check readiness and a smoke prediction before routing traffic.
48. **Why offer two deployment paths?** The static browser build supports free demonstrations and local text processing. The Docker service supports integrations, quotas, structured logging and aggregate monitoring.
