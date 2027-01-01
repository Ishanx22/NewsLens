# Experiments

## Protocol

After deduplication, stratified partitions contain 7,200 fit, 1,200 calibration, 1,200 threshold / selection and 2,400 test examples. Three stratified folds compare unigrams with unigrams plus bigrams inside each scikit-learn pipeline. Minimum document frequency is two and the cap is 24,000 features. The vectorizer learns IDF only on each training fold. The [registry](../newslens/static/registry.json) stores every CV mean. For SVM at C=1, adding bigrams increased CV macro F1 from 0.9548 to 0.9639.

[Google’s two-layer BERT](https://huggingface.co/google/bert_uncased_L-2_H-128_A-2) uses frozen Apache-2.0 weights at the revision in [encoder.py](../newslens/encoder.py). We mean-pool non-padding states up to 128 wordpieces and fit a logistic head. The experiment tests feature transfer without end-to-end fine tuning. No task labels update the encoder.

A logistic sigmoid fitted to calibration margins maps each classifier to the fake class probability. A validation grid from 0.40 to 0.60 in 0.005 steps maximizes macro F1, favoring 0.5 on ties. Only portable sparse models qualify for the serving runtime. Rank by mean of validation accuracy and macro F1, minus validation Brier, minus 0.001 per decimal MB and per ms of amortized inference. These resource penalties are engineering choices. SVM led validation macro F1 at 0.9683 versus 0.9666 for logistic regression. Timing can vary by host. Held-out labels never determine the default.

## Test results

| Model | Precision | Recall | Fake F1 | 95% accuracy interval | Cutoff | Fit s | ms/lead |
|---|---:|---:|---:|---|---:|---:|---:|
| SVM | .9653 | .9718 | .9685 | 96.29–97.58% | .420 | 11.57 | .104 |
| Logistic | .9773 | .9565 | .9668 | 96.08–97.50% | .585 | 11.10 | .106 |
| Bayes | .9355 | .9411 | .9383 | 93.04–94.88% | .485 | 11.14 | .119 |
| Tiny BERT | .8892 | .9241 | .9063 | 89.46–91.83% | .425 | 12.11 | .573 |

Fit includes selection and calibration operations within each model loop. BERT timing includes encoding all four partitions and reloading the encoder for the timed test pass. Linear inference starts with cleaned leads. These timings measure different pipelines. Use the dedicated HTTP benchmark for service latency. Percentile intervals bootstrap 1,000 resamples of test correctness with seed 42. Overlap and shared sources rule out strong claims about SVM superiority.

## Mistakes

The [error report](../reports/errors.json) recomputes production scores from the raw held-out articles. The 41 false positives had median full article length 587 words versus 379 for the 33 false negatives. Only lead text enters the model, so length is descriptive. Among 270 nonunanimous decisions, 68 split evenly. On real row 9163, SVM and BERT erred while logistic and Bayes were correct. On fake row 34221, SVM and logistic missed the label while Bayes and BERT caught it. Trade and market language figured prominently in the SVM explanation. Disagreement cuts both ways.

Abstention withheld 42 predictions, including 24 errors. Of 2,358 accepted leads, 50 remained incorrect. All headline metrics use the full test set. See the [model card](model-card.md) for the style stress test.
