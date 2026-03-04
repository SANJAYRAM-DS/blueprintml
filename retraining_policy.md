Defines when the system should trigger model retraining.

Retraining is required when:

1 Drift occurs
2 Performance degrades
3 New data accumulates

Example Retrain Policy
retrain_policy:

  triggers:

    - type: drift
      feature: monthly_charges
      psi_threshold: 0.25

    - type: performance_drop
      metric: recall
      drop_threshold: 0.1

    - type: new_data_volume
      rows: 5000

  retrain_mode: guided

  approval_required: true

Retraining Modes
Mode	Behavior
manual	human triggered
guided	human approval required
auto	automatic retraining