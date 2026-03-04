This file defines non-negotiable production safety rules.

These rules are applied by the Policy Engine.

Purpose:

prevent unsafe pipelines

enforce quality standards

block bad model promotion

Example
{
  "schema_version": "1.0",

  "data_validation_rules": {

    "abort_on_missing_target": true,

    "abort_on_schema_mismatch": true,

    "max_missing_ratio": 0.4

  },

  "leakage_rules": {

    "max_feature_target_corr": 0.95,

    "forbid_future_timestamp": true,

    "forbid_id_columns": true

  },

  "model_complexity_rules": {

    "max_tree_depth": 12,

    "min_rows_for_deep_model": 50000

  },

  "promotion_rules": {

    "min_metric_improvement": 0.02,

    "max_cv_variance": 0.05

  },

  "deployment_rules": {

    "max_latency_ms": 100,

    "require_model_card": true

  }

}
