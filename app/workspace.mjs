// All records below describe an invented workspace. IDs are local to this module.
export const projects = [
  {
    name: 'Bike demand',
    area: 'Applied ML',
    goal: 'Predict hourly rentals before deciding where to move bikes.',
    color: '#87d7ff',
  },
  {
    name: 'Vision lab',
    area: 'Deep learning',
    goal: 'Classify surface defects on parts from a small camera rig.',
    color: '#bcabff',
  },
  {
    name: 'Queue pilot',
    area: 'Product research',
    goal: 'Test a simpler way for repair shops to approve estimates.',
    color: '#7fe5ce',
  },
  {
    name: 'Signal desk',
    area: 'Engineering',
    goal: 'Build a daily alert that catches unusual sensor readings.',
    color: '#ffcb91',
  },
]

// [stable ID, title, source text, related IDs]. Make links navigable in both directions.
const notes = [
  [
    [
      'split',
      'Time-based validation',
      'A forecast should see only what was known at prediction time. Train on weeks 1 to 6, tune on week 7 and reserve week 8 for one final check. Fit scaling inside each training window.',
      'baseline drift',
    ],
    [
      'baseline',
      'The Lasso baseline',
      'The bike team has 48 candidate features and only eight weeks of observations. Start with standardized predictors and an L1 penalty. It can zero out weak coefficients and gives the team a compact benchmark.',
      'lasso overfit comparison',
    ],
    [
      'comparison',
      'Model comparison',
      'On the synthetic validation week, mean absolute error was 8.4 bikes per hour for the seasonal rule, 6.1 for Lasso and 6.4 for a small neural network. Keep Lasso for the pilot and check rainy hours separately.',
      'mae slices',
    ],
    [
      'lasso',
      'Lasso and subset selection',
      'Best subset limits the number of active predictors directly. Lasso penalizes their total absolute weight. When temperature and apparent temperature move together, the chosen feature can change across folds.',
      'stability',
    ],
    [
      'mae',
      'Cost of a missed rental',
      'An error of 4 and an error of 10 yield a mean absolute error of 7 bikes. That unit is easy for dispatchers to use, but it hides which stations were short.',
      'slices',
    ],
    [
      'slices',
      'Rainy-hour audit',
      'Group residuals by rain status. Check the sample count before comparing errors. A forecast that looks good overall can still fail on the wet morning commute.',
      'robust',
    ],
    [
      'stability',
      'Feature stability',
      'Repeat selection on rolling windows. If nearby stations swap rank across weeks, compare the group contribution before removing any one station.',
      'split',
    ],
    [
      'lag',
      'Lag features',
      'For a next-hour prediction, use the last closed hour and the same hour last week. Never include a count that is still being collected.',
      'split',
    ],
    [
      'dispatch',
      'Rebalancing threshold',
      'A 12-bike shortfall is worth sending a van only if another station has spare capacity. Score the policy separately from forecast accuracy.',
      'comparison lag',
    ],
    [
      'season',
      'Seasonal reference',
      'The first benchmark copies the count for the same weekday and hour from last week. It costs almost nothing to compute and gives a meaningful comparison.',
      'baseline lag',
    ],
  ],
  [
    [
      'overfit',
      'Reading learning curves',
      'Training loss fell from 0.41 to 0.13 while validation loss rose after epoch 9. Save the best validation checkpoint and check whether near-duplicate frames cross the split.',
      'groups augment',
    ],
    [
      'groups',
      'Split by component',
      'Ten photos of the same scratched part are related examples. Keep all ten in one fold so validation measures performance on new parts.',
      'split',
    ],
    [
      'backprop',
      'Backpropagation',
      'A weight influences the loss through intermediate activations. Starting at the loss, multiply the upstream derivative by each local derivative and add contributions where paths meet.',
      'relu finite',
    ],
    [
      'relu',
      'ReLU activations',
      'A unit with preactivation −2 returns zero and carries no gradient through that branch. A unit at 3 passes both the value and the upstream gradient.',
      'filters',
    ],
    [
      'filters',
      'Convolutional filters',
      'A shared 3 × 3 kernel responds to a small pattern at many positions. Each patch contributes to the gradient of the same weights.',
      'backprop augment',
    ],
    [
      'finite',
      'Gradient check',
      'Perturb one weight up and down by a small step. Compare the centered difference with the analytic derivative, away from activation kinks.',
      'backprop',
    ],
    [
      'augment',
      'Augmentation limits',
      'Small shifts model camera movement. Flipping the embossed part number creates examples that the production camera will never see.',
      'groups',
    ],
    [
      'threshold',
      'Choosing a threshold',
      'Lowering the defect threshold catches more true defects and sends more parts to manual inspection. Choose a point that fits the review budget.',
      'cost',
    ],
    [
      'recall',
      'False negatives',
      'A sample with 18 detected defects and two missed defects has recall of 90%. Keep the denominator visible when sample sizes are small.',
      'threshold groups',
    ],
  ],
  [
    [
      'trial',
      'One-shop pilot',
      'Run the new form with one mechanic for five estimates. Track repeated fields and elapsed time before deciding whether to expand.',
      'friction metric',
    ],
    [
      'friction',
      'Intake observation',
      'The service desk records the bike model on paper and enters it again for the estimate. The mechanic already has a ticket number that could link the two steps.',
      'handoff',
    ],
    [
      'handoff',
      'Prototype decision',
      'Prefill the estimate from the intake ticket. Show the original entry beside any edited field so the mechanic can catch an incorrect match.',
      'trial',
    ],
    [
      'metric',
      'Success criterion',
      'The pilot succeeds if a mechanic retypes fewer fields without increasing correction requests. A small trial can expose friction but cannot estimate a rollout effect.',
      'cost',
    ],
    [
      'cost',
      'Review budget',
      'Each extra manual check takes two minutes. Ten checks use 20 minutes of a half-hour review slot before rework.',
      'threshold',
    ],
    [
      'interview',
      'Interview guide',
      'Ask the mechanic to walk through the last estimate they corrected. Record where the first mistake entered the process.',
      'friction',
    ],
    [
      'rollout',
      'Expansion gate',
      'Collect five more observations if correction rates are ambiguous. Expand to a second shop only after the form handles a shared ticket.',
      'metric handoff',
    ],
  ],
  [
    [
      'drift',
      'Signal drift',
      'A changed sensor offset can look like a real increase in demand. Compare the last seven daily medians with a reference week and inspect installation logs.',
      'median missing',
    ],
    [
      'median',
      'Rolling median',
      'A single spike can move an average far from most observations. The median of 11, 12, 12, 13 and 96 is 12.',
      'robust',
    ],
    [
      'robust',
      'Robust regression',
      'A squared loss assigns larger influence to extreme residuals. Huber loss grows linearly beyond a threshold, which tempers that influence without dropping observations.',
      'drift',
    ],
    [
      'missing',
      'Missing readings',
      'A missing hour is different from an observed zero. Preserve a missingness flag and report coverage beside each daily aggregate.',
      'lag',
    ],
    [
      'replay',
      'Event replay',
      'Inject a missing hour, a short spike and a sustained offset. The pipeline should distinguish data gaps from a persistent shift.',
      'drift dedup',
    ],
    [
      'dedup',
      'Idempotent updates',
      'Use station, sensor and timestamp as a composite key. Replaying a batch should leave the number of readings unchanged.',
      'missing',
    ],
    [
      'alerts',
      'Alert policy',
      'Page only after three consecutive abnormal intervals. Put isolated spikes in the daily digest with the raw time window attached.',
      'replay median',
    ],
  ],
]
// Companion study notes. Each observation belongs to a fictional project.
notes[0].push(
  [
    'rain',
    'Rain changes the ranking',
    'Across 24 rainy hours, Lasso missed by 10 bikes per hour on average. The neural network missed by 7. Both predictions were scored on the same station totals.',
    'slices weather',
  ],
  [
    'dry',
    'The other 144 hours',
    'In dry weather, Lasso averaged 5.45 bikes of error per hour and the network averaged 6.30. Dry hours account for six out of every seven validation observations.',
    'rain weighted',
  ],
  [
    'weighted',
    'Rebuilding the weekly score',
    'Combine the slices by hour count. For Lasso, (144 × 5.45 + 24 × 10) / 168 = 6.1. For the network, (144 × 6.3 + 24 × 7) / 168 = 6.4.',
    'comparison rain',
  ],
  [
    'weather',
    'What was known at dispatch?',
    'Use the rain forecast available at dispatch time when choosing a model. Observed rain is useful for scoring a slice afterward, but it leaks future information into a routing rule.',
    'lag switchtest',
  ],
  [
    'switchtest',
    'Test the weather rule',
    'Freeze two policies before the final week. Compare always using Lasso with switching to the network when rain is forecast. Include false alarms and missed showers in the score.',
    'split dispatch',
  ],
  [
    'sample',
    'Uncertainty in a storm',
    'The 24 rainy hours include all times of day. Morning errors have not been scored separately. These observations could come from just two storms. Check errors across multiple storm systems before treating the difference as stable.',
    'rain blocks',
  ],
  [
    'blocks',
    'Block bootstrap',
    'Resample whole weather episodes together. A sample of independent hours would discard the dependence between adjacent observations in a long storm.',
    'stability',
  ],
  [
    'sparse',
    'A feature budget',
    'A station display can poll only six sensors. A cardinality constraint expresses that limit directly. An L1 penalty may leave more than six coefficients active.',
    'lasso',
  ],
  [
    'ridge',
    'Correlated predictors',
    'Temperature and apparent temperature move together. Ridge regression can share their weight, while a sparse fit may concentrate most of it on one column.',
    'lasso stability',
  ],
  [
    'elastic',
    'Elastic net',
    'Combine absolute and squared penalties to keep some sparsity while stabilizing groups of correlated inputs. Tune the mixing ratio inside the training period.',
    'ridge split',
  ],
  [
    'quantile',
    'Stocking for the upper tail',
    'If shortages are more costly than idle bikes, estimate a high conditional quantile. Check how often demand exceeds it on unseen days.',
    'dispatch mae',
  ],
  [
    'censor',
    'Empty docks hide demand',
    'A station that ran out of bikes at noon recorded no afternoon rentals. Treating those zeros as low demand would reinforce the shortage.',
    'missing dispatch',
  ],
  [
    'holiday',
    'Holiday features',
    'Encode public holidays with a calendar that was available at prediction time. Keep a separate flag for a last-minute closure announced after dispatch.',
    'lag season',
  ],
  [
    'pool',
    'Sharing station history',
    'New stations have few observations. Start with a neighborhood forecast and allow a station-specific adjustment to grow as local data arrives.',
    'season ridge',
  ],
  [
    'units',
    'Units before optimization',
    'Scaling a column changes the cost of its coefficient under a penalty. Standardize continuous predictors using training statistics and save those values for inference.',
    'baseline elastic',
  ],
)
notes[1].push(
  [
    'attention',
    'Attention over image patches',
    'Each patch contributes a key and a value. A query scores the keys, and softmax turns those scores into weights for combining values.',
    'patches softmax',
  ],
  [
    'patches',
    'Patch count and resolution',
    'A 224 by 224 image split into 16 by 16 blocks gives 196 tokens before any special tokens. Halving the patch width quadruples that count.',
    'filters',
  ],
  [
    'position',
    'Why position matters',
    'If two patches trade places, attention without positional information cannot infer their original locations from order alone. Add position features before comparing surface regions.',
    'attention',
  ],
  [
    'softmax',
    'Stable softmax',
    'Subtract the largest logit before exponentiation. The common factor cancels when dividing by the sum and keeps the largest exponent at zero.',
    'loss',
  ],
  [
    'loss',
    'Cross-entropy',
    'For a scratched part, increasing the probability assigned to the correct class from 0.2 to 0.8 lowers its negative log loss from about 1.61 to 0.22.',
    'threshold',
  ],
  [
    'chain',
    'The chain rule in one unit',
    'With input 2 and a positive ReLU output, an upstream gradient of 4 becomes a weight gradient of 8. Changing the sign of the preactivation can shut that path off.',
    'relu backprop',
  ],
  [
    'jacobian',
    'Vector gradients',
    'Reverse mode multiplies an upstream vector by a local Jacobian without materializing the full derivative matrix. This is useful when many weights feed one loss.',
    'chain',
  ],
  [
    'resnet',
    'Identity shortcuts',
    'For a block that returns x + F(x), the derivative includes a direct path through x. Even when the residual branch contributes little, the shortcut can carry a gradient.',
    'jacobian',
  ],
  [
    'dropout',
    'Dropout at evaluation',
    'Inverted dropout rescales active units during training. In evaluation mode the full layer runs without random masking, so the same photo should give repeatable logits.',
    'overfit',
  ],
  [
    'batch',
    'Batch normalization',
    'During training a layer tracks activation statistics. When scoring one camera frame, use the stored estimates and check that evaluation mode is enabled.',
    'dropout',
  ],
  [
    'steps',
    'Learning rate sweep',
    'Train identical initial weights at several step sizes. Watch for divergence early and compare validation loss after the same number of updates.',
    'finite overfit',
  ],
  [
    'imbalance',
    'Accuracy under imbalance',
    'Only 12 of 600 parts have visible damage. Predicting clean for every part would score 98% accuracy and miss every damaged part.',
    'recall',
  ],
  [
    'precision',
    'Inspection precision',
    'If 15 items are flagged and 9 are defective, precision is 60%. The other six consume inspection time even though they are sound.',
    'threshold imbalance',
  ],
  [
    'calibration',
    'Confidence calibration',
    'Among images scored near 0.8, check whether roughly four in five are actually defective. Calibrate on held-out examples before treating scores as probabilities.',
    'precision loss',
  ],
  [
    'cam',
    'Separating scratches from glare',
    'Capture the same component under two lamp positions. If the predicted scratch moves with the reflection, inspect the lighting before adding more model layers.',
    'groups augment',
  ],
  [
    'transfer',
    'A frozen backbone',
    'Freeze the feature extractor and train only a small classification head first. Compare with partial fine-tuning using the same component-level split.',
    'groups steps',
  ],
)
notes[2].push(
  [
    'timing',
    'Time to approval',
    'Start the timer when the mechanic opens the intake ticket. Stop it at approval. Report time spent waiting for a customer separately from time spent entering data.',
    'trial metric',
  ],
  [
    'rework',
    'A correction counter',
    'Count edits made after approval separately from fixes made during entry. This distinguishes avoidable rework from normal form completion.',
    'handoff timing',
  ],
  [
    'handover',
    'Two mechanics, one ticket',
    'A second mechanic opens an old estimate while the first changes the part count. Show the saved revision before accepting another update.',
    'handoff dedup',
  ],
  [
    'undo',
    'Recovering from a bad match',
    'An intake ticket may be attached to the wrong bike. Offer a way to undo prefill and preserve manual edits for review.',
    'handoff',
  ],
  [
    'shadow',
    'Observe before changing the form',
    'Watch one ordinary repair without prompting the mechanic. Mark every time information is copied between paper, the intake screen and the estimate.',
    'friction',
  ],
  [
    'wait',
    'The queue behind the desk',
    'At six arrivals per hour and an average stay of twenty minutes, a stable system holds two jobs on average. The peak queue can still exceed that figure.',
    'timing',
  ],
  [
    'scope',
    'Pilot boundaries',
    'The first trial covers single-bike estimates only. Test group bookings separately because several bikes can share the same phone number.',
    'rollout undo',
  ],
  [
    'cohort',
    'Compare like with like',
    'Separate first-time repairs from repeat service before comparing form times. A shift toward repeat jobs could make a slow form look fast.',
    'rework metric',
  ],
)
notes[3].push(
  [
    'watermark',
    'Late arrivals',
    'A sensor uploaded the 09:00 batch at 09:17. Recompute the affected window by event time and record when the correction became visible.',
    'replay',
  ],
  [
    'zone',
    'Repeated clock hours',
    'Store timestamps with an explicit offset. During the autumn clock change, two distinct readings can share the same local hour label.',
    'dedup watermark',
  ],
  [
    'schema',
    'Schema changes',
    'A firmware update renamed the temperature field. Reject unknown versions into a review queue instead of quietly filling missing columns with zeros.',
    'missing',
  ],
  [
    'scale',
    'Median absolute deviation',
    'For readings 10, 11, 12, 13 and 96, the median is 12 and the median absolute deviation is 1. Flag the last value for investigation.',
    'median robust',
  ],
  [
    'fresh',
    'Freshness check',
    'Compare the latest event time with the expected reporting interval. A flat chart and a stale connection can look identical without a freshness indicator.',
    'missing alerts',
  ],
  [
    'cooldown',
    'Alert cooldown',
    'After opening an incident, append new evidence to the same incident until readings return to normal. Keep the highest observed severity.',
    'alerts',
  ],
  [
    'version',
    'Reproducible replay',
    'Pin the parser version, input window and threshold settings. A replay of the same batch should explain whether a change came from data or code.',
    'schema replay',
  ],
  [
    'recovery',
    'Recovery window',
    'Require two healthy intervals to close an alert. Test the rule against an alternating sequence so a noisy sensor cannot repeatedly reopen the same issue.',
    'cooldown',
  ],
)
const skills = [
  [
    'audit',
    'Check for leakage',
    'Walk backward from the prediction time. For every input, record when it first becomes available.',
    'split lag groups',
  ],
  [
    'compare',
    'Compare models',
    'Use the same evaluation window, score, and rows for all candidates. Report the baseline alongside the winner.',
    'baseline comparison',
  ],
  [
    'teach',
    'Teach a concept',
    'State the intuition, work through a small example and ask what changes when one assumption breaks.',
    'backprop relu',
  ],
  [
    'debug',
    'Check a gradient',
    'Freeze random inputs and compare centered differences against reverse-mode gradients.',
    'finite',
  ],
  [
    'pilot',
    'Design a pilot',
    'Name one decision and its smallest observable test. Pick the stop rule before starting.',
    'trial metric',
  ],
  [
    'brief',
    'Summarize a project',
    'Find the most recent decision, the evidence behind it and the next open task.',
    'handoff comparison',
  ],
  [
    'review',
    'Review a pipeline',
    'Replay a batch twice, remove an interval, then check for false alarms and duplicate rows.',
    'replay dedup',
  ],
  [
    'digest',
    'Prepare a digest',
    'Collect open priorities and abnormal signals. Group them by project and link back to each source.',
    'alerts drift',
  ],
]
function record([id, name, text, related], project, kind) {
  return { id, name, text, project, kind, links: related.split(' ') }
}
export const records = notes.flatMap((rows, i) => rows.map((row) => record(row, i, 'note')))
export const byId = new Map(records.map((row) => [row.id, row]))
for (const r of records) {
  for (const id of r.links) {
    const peer = byId.get(id)
    if (!peer.links.includes(r.id)) peer.links.push(r.id)
  }
}
for (const row of skills) {
  const r = record(row, byId.get(row[3].split(' ')[0]).project, 'skill')
  records.push(r)
  byId.set(r.id, r)
}
export const tasks = [
  { source: 'comparison', title: 'Validate the bike forecast', due: 'Today' },
  { source: 'overfit', title: 'Review the learning curves', due: 'Today' },
  { source: 'trial', title: 'Draft the pilot checklist', due: 'Tomorrow' },
  { source: 'replay', title: 'Replay a sensor outage', due: 'Friday' },
]
// The offline replay and guided conversation share the same synthetic evidence.
const conversation = [
  {
    question: 'Hey Atlas, let’s get back to the bike forecast. Where did we leave off?',
    answer:
      'Lasso won for the week, but you wanted to check the morning commute before dropping the neural network.',
    refs: ['slices', 'comparison'],
  },
  {
    question: 'Yeah, I was wondering if Lasso still wins when it rains.',
    answer:
      'Actually, the network did better in the rain. It missed by seven bikes an hour, compared with ten for Lasso.',
    refs: ['rain', 'weighted'],
  },
  {
    question: 'Hang on, are those just the rainy mornings or every hour it rained?',
    answer: 'All twenty-four rainy hours. We don’t have a separate score for mornings yet.',
    refs: ['sample', 'rain'],
  },
  {
    question: 'So why don’t we just switch to the network whenever it rains?',
    answer: 'The van leaves at seven. How would the driver know it’s going to rain at eight?',
    refs: ['weather', 'lag'],
  },
  {
    question: 'Ah, I see what I did there. I used the actual weather.',
    answer: 'What could you use instead that the driver already had at seven?',
    refs: ['lag', 'weather'],
  },
  {
    question: 'We’d have the forecast by then, so we could try that and see how often it steers us wrong.',
    answer:
      'Exactly. Keep Lasso as the baseline, test the forecast rule on week eight, and score mornings separately.',
    refs: ['switchtest', 'split'],
  },
  {
    question: 'Can you pull up the note so I can pick it up from there?',
    answer: 'It’s called “Test the weather rule.” Your next step is to validate the bike forecast.',
    refs: ['switchtest', 'comparison'],
  },
].reduceRight((followUp, turn) => ({ ...turn, followUp }), null)
export const prompts = [
  conversation,
  {
    question: 'Why try Lasso before a neural network?',
    answer:
      'We have 48 features and only eight weeks of data. Lasso gives us a compact starting point. On the validation week it missed by 6.1 bikes per hour on average, compared with 6.4 for the network.',
    next: 'Compare the two models during rainy hours before committing to a deployment.',
    refs: ['baseline', 'comparison', 'slices'],
    followUp: {
      question: 'Does Lasso still win when it rains?',
      answer:
        'No. Across 24 rainy hours, the network missed by 7 bikes per hour and Lasso missed by 10. The other 144 hours were dry, so they drove the weekly average.',
      next: 'Keep Lasso as the default. Test the network as a rainy-day alternative before switching.',
      refs: ['rain', 'weighted', 'sample'],
      followUp: {
        question: 'How do we test that without leaking future data?',
        answer:
          'Use the weather forecast available when the van leaves. Choosing a model using the rain we observed later would give the test an unfair advantage.',
        next: 'Freeze the rule before week eight. Score it against Lasso on every hour, including false alarms and missed showers.',
        refs: ['weather', 'switchtest', 'split'],
      },
    },
  },
  {
    question: 'How can I tell if the vision model is overfitting?',
    answer:
      'After epoch 9, training loss keeps falling while validation loss rises. Select a checkpoint using validation loss, then check the split. A photo of the same part in both sets can make the score misleading.',
    next: 'Group frames by component and rerun validation.',
    refs: ['overfit', 'groups'],
  },
  {
    question: 'Explain backpropagation with a ReLU.',
    answer:
      'Imagine a single unit with input 2 and weight 1.5. Its preactivation is 3, so ReLU passes the value through. If the loss gradient at the output is 4, the weight gradient is 4 × 1 × 2 = 8.',
    next: 'Try a weight of −1. The preactivation becomes negative and the gradient through this branch is zero.',
    refs: ['backprop', 'relu', 'finite'],
  },
  {
    question: 'What is the smallest useful pilot?',
    answer:
      'Try five estimates with one mechanic. The intake ticket already holds the bike model, so the prototype can fill that field automatically. Count repeated entries and corrections.',
    next: 'Review the five tickets before extending the pilot.',
    refs: ['friction', 'trial', 'metric'],
  },
  {
    question: 'What should the sensor pipeline flag?',
    answer:
      'Treat a missing reading as a gap and a sudden spike as a candidate for the digest. A sustained offset deserves a separate alert after three consecutive intervals.',
    next: 'Replay all three scenarios and verify that a second run produces no duplicate readings.',
    refs: ['missing', 'alerts', 'replay'],
  },
]
// Twelve sample weeks, Monday first. Values are counts, never Git events.
export const activity = [
  [
    'Commits',
    '3522401 4435200 2354310 3342501 2533400 4424301 2352400 3543310 4325500 2543410 3534201 4235400',
  ],
  [
    'Notes updated',
    '5363411 3445510 4532421 2544310 4345201 2534410 5443500 2435410 5533401 2434510 4542310 4355401',
  ],
].map(([label, series]) => ({ label, days: series.replaceAll(' ', '').split('').map(Number) }))

// Illustrative week. A correct rain call saves 3 bikes of absolute error,
// while each false alarm adds 0.85. Use hundredths for exact comparisons.
export function forecastScore(missed, falseAlarms) {
  const baseline = 24 * 1000 + 144 * 545
  const difference = falseAlarms * (630 - 545) - (24 - missed) * (1000 - 700)
  return {
    baseline: baseline / 16800,
    switched: (baseline + difference) / 16800,
    difference: difference / 100,
  }
}
