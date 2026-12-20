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
export const prompts = [
  {
    question: 'Why try Lasso before a neural network?',
    answer:
      'We have 48 features and only eight weeks of data. Lasso gives us a compact starting point. On the validation week it missed by 6.1 bikes per hour on average, compared with 6.4 for the network.',
    next: 'Compare the two models during rainy hours before committing to a deployment.',
    refs: ['baseline', 'comparison', 'slices'],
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
