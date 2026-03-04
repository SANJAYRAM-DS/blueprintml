This defines how production models are monitored.

Monitoring prevents silent model failure.

Monitoring Layers

Production ML requires three monitoring layers.

1 Input Data Monitoring

Detects data drift.

Example:

method: PSI
threshold: 0.2


Features monitored:

numeric_features
categorical_features
missing_ratios

2 Prediction Monitoring

Detects prediction distribution drift.

Example:

method: KS test
threshold: 0.05


Checks:

prediction probability distribution
class balance shift

3 Performance Monitoring

Detects model accuracy degradation.

Example:

metric: recall
alert_threshold: 10% drop

Monitoring JSON Example
monitoring:

  input_drift:

    method: PSI
    threshold: 0.2

  prediction_drift:

    method: KS
    threshold: 0.05

  performance:

    metric: recall
    drop_threshold: 0.1