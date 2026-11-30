# Experiment protocol

Freeze config, features, capture partitions, held-out families and labels before any final test run. Defaults: seed 42, 64-flow disjoint windows, at least 5 predictions per class, alpha 0.10 for marginal conformal coverage, warning target 0.05 and escalation target 0.01 per eligible window. The scale split and threshold split are independent. At least 99 eligible threshold windows are required for a finite 1% split-calibration threshold; this count does not guarantee a precise false-alarm estimate.

## Prespecified monitoring evaluation

Let the reference error be the classifier's model_val error at its chosen decision threshold. A candidate degradation window has retrospective error greater than reference error + 0.10. A degradation event contains at least two consecutive candidate windows within one capture. The code labels the full sustained run retrospectively. Detection delay is the first escalation's offset from the event's first window, in windows. It is not a real-time latency claim. No early-warning lead time is reported.

Monitor outputs are computed before the evaluator consults these labels. Report events missed, alert precision on degraded windows, error capture and nondegraded alert rates. Unknown family membership does not by itself label a window as degraded. For the synthetic fixture, captures are generated groups and order is simulation order. For supplied CSVs, order is manifest order unless separately authenticated. E3 requires a dedicated real temporal protocol and is not marked complete here.

Signal normalization uses empirical mid-ranks with linear interpolation in the observed range and exponential tails beyond its endpoints. Tail scale is the maximum of reference standard deviation, 5% of its range, one millionth of its absolute median, and 1e-8. This fixed transform prevents the finite reference maximum from automatically saturating all larger observations at one. The independent threshold split still determines operating points; normalization is not a p-value or correctness probability.

Paired 95% bootstrap intervals resample capture-level alert-rate differences, with equal weight per capture, rather than treating correlated flows as independent. These intervals describe alert rates only. They do not establish a gain in event detection, and synthetic captures are not independent real network scenarios. Fewer than five eligible captures yields an insufficient-data result.

## Interpretation limits

Class mixture changes affect window sample counts, predicted labels, uncertainty and novelty; equal class weighting does not prove invariance of the fused score. Missing-class windows are explicitly unscored. One-dimensional Wasserstein comparisons average over features and can miss dependence changes. Ridge residualization can extrapolate poorly outside its reference context. High model confidence under shift can limit conformal-monitor sensitivity. Conservative empirical ranks can create ties and reduce alert rates or detection power. Reporting achieved validation and held-out null rates is mandatory.

E1, E2, E4, E6 and E7 are executable as synthetic demonstrations. Real-data E1/E2 require authentic input and defensible partitions. E4 requires documented controlled resampling. E5 remains blocked on validated feature harmonization. Hyperparameter sweeps, external published baselines and repeated independent authentic scenarios remain future experimental work.
