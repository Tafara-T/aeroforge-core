use serde::{Serialize, Deserialize};
use crate::mission_contracts::{
    PlanningResult, MissionAlternative, PlanningMetadata, TaskGraph, TaskDependency,
    DecompositionMethod, TaskDecompositionRules, ObjectiveType, ObjectiveValue,
    ResourceConsumption, AggregateConstraintResult, RiskAssessment, ConfidenceAssessment, CalibrationMethod,
};
use crate::mission_model::Task;
use std::collections::{HashMap, HashSet};
use pyo3::prelude::*;
use pyo3::exceptions::PyValueError;

// ============================================================================
// STAGE 4: Local Planning Types (Scoped to mission_planner.rs)
// ============================================================================

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub enum SeverityLevel {
    Low,
    Medium,
    High,
    Critical,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub enum TriggerType {
    ResourceConflict,
    PredictiveFailure,
    DeadlineViolation,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReplanningTrigger {
    pub trigger_type: TriggerType,
    pub affected_resource_id: String,
    pub affected_entity_id: Option<String>, // task_id or segment_id
    pub severity: SeverityLevel,
    pub rationale: String,
    pub suggested_action: String,
}

// ============================================================================

#[pyclass]
pub struct PyMissionPlanner {
    decomposition_rules: TaskDecompositionRules,
}

#[pymethods]
impl PyMissionPlanner {
    #[new]
    pub fn new() -> Self {
        PyMissionPlanner {
            decomposition_rules: TaskDecompositionRules {
                max_decomposition_depth: 3,
                allowed_methods: vec![DecompositionMethod::TemplateBased { template_id: "default".to_string() }],
                prohibited_inventions: vec!["autonomous_waypoint_generation".to_string()],
                require_approval_for_novel_tasks: true,
            },
        }
    }

    pub fn generate_plan(
        &self,
        mission_id: String,
        constraint_results_json: String,
        risk_assessments_json: String,
    ) -> PyResult<String> {
        let constraint_results: Vec<AggregateConstraintResult> = serde_json::from_str(&constraint_results_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse constraint results: {}", e)))?;
        
        let risk_assessments: Vec<RiskAssessment> = serde_json::from_str(&risk_assessments_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse risk assessments: {}", e)))?;

        let mut feasible_alternatives = Vec::new();
        let mut infeasible_alternatives = Vec::new();

        for i in 0..3 {
            let alternative_id = format!("alt_{}", i + 1);
            
            let task_graph = TaskGraph {
                tasks: vec![
                    Task {
                        task_id: crate::mission_model::TaskId(format!("task_{}_1", i + 1)),
                        description: format!("Task 1 for alternative {}", i + 1),
                        dependencies: vec![],
                        constraints: vec![],
                    },
                    Task {
                        task_id: crate::mission_model::TaskId(format!("task_{}_2", i + 1)),
                        description: format!("Task 2 for alternative {}", i + 1),
                        dependencies: vec![crate::mission_model::TaskId(format!("task_{}_1", i + 1))],
                        constraints: vec![],
                    },
                ],
                dependencies: vec![
                    TaskDependency {
                        predecessor: format!("task_{}_1", i + 1),
                        successor: format!("task_{}_2", i + 1),
                        dependency_type: "FinishToStart".to_string(),
                    },
                ],
                generation_method: DecompositionMethod::TemplateBased { template_id: "default".to_string() },
                contains_novel_tasks: false,
                novel_task_approvals: vec![],
            };

            let mut objective_values = HashMap::new();
            match i {
                0 => {
                    objective_values.insert(ObjectiveType::MissionDuration, ObjectiveValue { value: 30.0, unit: "minutes".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::EnergyConsumption, ObjectiveValue { value: 500.0, unit: "Wh".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::OperationalCost, ObjectiveValue { value: 150.0, unit: "USD".to_string(), uncertainty: None });
                }
                1 => {
                    objective_values.insert(ObjectiveType::MissionDuration, ObjectiveValue { value: 45.0, unit: "minutes".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::EnergyConsumption, ObjectiveValue { value: 350.0, unit: "Wh".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::OperationalCost, ObjectiveValue { value: 100.0, unit: "USD".to_string(), uncertainty: None });
                }
                2 => {
                    objective_values.insert(ObjectiveType::MissionDuration, ObjectiveValue { value: 60.0, unit: "minutes".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::EnergyConsumption, ObjectiveValue { value: 250.0, unit: "Wh".to_string(), uncertainty: None });
                    objective_values.insert(ObjectiveType::OperationalCost, ObjectiveValue { value: 80.0, unit: "USD".to_string(), uncertainty: None });
                }
                _ => unreachable!(),
            }

            let constraint_evaluation = if i < constraint_results.len() {
                constraint_results[i].clone()
            } else {
                AggregateConstraintResult {
                    hard_gate_violations: vec![],
                    regulatory_gate_violations: vec![],
                    mission_requirement_violations: vec![],
                    soft_preference_violations: vec![],
                    missing_evidence: vec![],
                    unreliable_evidence: vec![],
                    is_executable: true,
                    blocking_reason: None,
                }
            };

            let risk_assessment = if i < risk_assessments.len() {
                risk_assessments[i].clone()
            } else {
                RiskAssessment {
                    mission_id: mission_id.clone(),
                    assessment_timestamp: chrono::Utc::now(),
                    safety_risk: "Low".to_string(),
                    operational_risk: "Low".to_string(),
                    technical_risk: "Low".to_string(),
                    regulatory_risk: "Negligible".to_string(),
                    effectiveness_risk: "Low".to_string(),
                    identified_hazards: vec![],
                    blocking_hazards: vec![],
                    mission_success_estimate: None,
                    assessment_confidence: ConfidenceAssessment {
                        confidence_level: 0.8,
                        confidence_definition: "Demo confidence".to_string(),
                        calibration_method: CalibrationMethod::Uncalibrated { reason: "Demo".to_string() },
                        confidence_reducers: vec![],
                    },
                    known_hazard_gaps: vec![],
                    model_limitations: vec![],
                }
            };

            let resource_consumption = ResourceConsumption {
                energy_wh: objective_values.get(&ObjectiveType::EnergyConsumption).map(|v| v.value).unwrap_or(0.0),
                time_s: objective_values.get(&ObjectiveType::MissionDuration).map(|v| v.value * 60.0).unwrap_or(0.0),
                cost_units: objective_values.get(&ObjectiveType::OperationalCost).map(|v| v.value).unwrap_or(0.0),
            };

            let alternative = MissionAlternative {
                alternative_id: alternative_id.clone(),
                task_graph,
                objective_values,
                constraint_evaluation: constraint_evaluation.clone(),
                risk_assessment,
                resource_consumption,
            };

            if constraint_evaluation.is_executable {
                feasible_alternatives.push(alternative);
            } else {
                infeasible_alternatives.push((alternative, constraint_evaluation.hard_gate_violations));
            }
        }

        let pareto_front = compute_pareto_front(&feasible_alternatives);

        let planning_metadata = PlanningMetadata {
            candidates_generated: 3,
            candidates_filtered_by_hard_constraints: infeasible_alternatives.len(),
            pareto_optimal_count: pareto_front.len(),
            objectives_considered: vec![
                ObjectiveType::MissionDuration,
                ObjectiveType::EnergyConsumption,
                ObjectiveType::OperationalCost,
            ],
            planner_version: "1.0.0".to_string(),
            decomposition_rules: self.decomposition_rules.clone(),
            known_limitations: vec!["Demo planner with fixed alternatives".to_string()],
        };

        let result = PlanningResult {
            mission_id,
            feasible_alternatives,
            infeasible_alternatives,
            pareto_front,
            planning_metadata,
        };

        serde_json::to_string(&result)
            .map_err(|e| PyValueError::new_err(format!("Failed to serialize result: {}", e)))
    }

    // =========================================================================
    // STAGE 4: PyO3 Bindings for Advanced Task Graph Optimization
    // =========================================================================

    #[pyo3(signature = (predictions_json, schedule_json))]
    pub fn evaluate_predictive_risk_py(
        &self,
        predictions_json: String,
        schedule_json: String,
    ) -> PyResult<String> {
        let predictions: Vec<crate::mission_contracts::CapabilityPrediction> = serde_json::from_str(&predictions_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse predictions: {}", e)))?;
        let schedule: Vec<crate::mission_model::TaskScheduleEntry> = serde_json::from_str(&schedule_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse schedule: {}", e)))?;

        let triggers = evaluate_predictive_risk(&predictions, &schedule);
        serde_json::to_string(&triggers)
            .map_err(|e| PyValueError::new_err(format!("Failed to serialize triggers: {}", e)))
    }

    #[pyo3(signature = (schedule_json))]
    pub fn resolve_resource_conflicts_py(
        &self,
        schedule_json: String,
    ) -> PyResult<String> {
        let schedule: Vec<crate::mission_model::TaskScheduleEntry> = serde_json::from_str(&schedule_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse schedule: {}", e)))?;

        let (resolved_schedule, triggers) = resolve_resource_conflicts(schedule);
        let result = serde_json::json!({
            "resolved_schedule": resolved_schedule,
            "triggers": triggers
        });
        serde_json::to_string(&result)
            .map_err(|e| PyValueError::new_err(format!("Failed to serialize result: {}", e)))
    }

    #[pyo3(signature = (schedule_json, mission_start_time_iso, mission_deadline_iso))]
    pub fn optimize_schedule_py(
        &self,
        schedule_json: String,
        mission_start_time_iso: Option<String>,
        mission_deadline_iso: Option<String>,
    ) -> PyResult<String> {
        let schedule: Vec<crate::mission_model::TaskScheduleEntry> = serde_json::from_str(&schedule_json)
            .map_err(|e| PyValueError::new_err(format!("Failed to parse schedule: {}", e)))?;

        let start_time = mission_start_time_iso.map(|s| {
            chrono::DateTime::parse_from_rfc3339(&s).map(|dt| dt.with_timezone(&chrono::Utc))
        }).transpose().map_err(|e| PyValueError::new_err(format!("Invalid start time: {}", e)))?;

        let deadline = mission_deadline_iso.map(|s| {
            chrono::DateTime::parse_from_rfc3339(&s).map(|dt| dt.with_timezone(&chrono::Utc))
        }).transpose().map_err(|e| PyValueError::new_err(format!("Invalid deadline: {}", e)))?;

        let (triggers, makespan) = optimize_schedule(&schedule, start_time, deadline);
        let result = serde_json::json!({
            "triggers": triggers,
            "makespan_min": makespan
        });
        serde_json::to_string(&result)
            .map_err(|e| PyValueError::new_err(format!("Failed to serialize result: {}", e)))
    }
}

// Pure Rust helper function, completely outside the #[pymethods] block
fn compute_pareto_front(alternatives: &[MissionAlternative]) -> Vec<MissionAlternative> {
    let mut pareto_front = Vec::new();

    for (i, alt_i) in alternatives.iter().enumerate() {
        let mut is_dominated = false;

        for (j, alt_j) in alternatives.iter().enumerate() {
            if i == j { continue; }

            let objectives = [
                ObjectiveType::MissionDuration,
                ObjectiveType::EnergyConsumption,
                ObjectiveType::OperationalCost,
            ];

            let mut all_better_or_equal = true;
            let mut at_least_one_strictly_better = false;

            for obj in &objectives {
                let val_i = alt_i.objective_values.get(obj).map(|v| v.value).unwrap_or(f64::MAX);
                let val_j = alt_j.objective_values.get(obj).map(|v| v.value).unwrap_or(f64::MAX);

                if val_j > val_i {
                    all_better_or_equal = false;
                    break;
                }
                if val_j < val_i {
                    at_least_one_strictly_better = true;
                }
            }

            if all_better_or_equal && at_least_one_strictly_better {
                is_dominated = true;
                break;
            }
        }

        if !is_dominated {
            pareto_front.push(alt_i.clone());
        }
    }

    pareto_front
}

// ============================================================================
// STAGE 4: Predictive Risk Evaluation
// ============================================================================

/// Evaluates a list of capability predictions alongside the schedule to identify
/// high-risk predictive states that require replanning or operator intervention.
pub fn evaluate_predictive_risk(
    predictions: &[crate::mission_contracts::CapabilityPrediction],
    schedule: &[crate::mission_model::TaskScheduleEntry],
) -> Vec<ReplanningTrigger> {
    let mut triggers = Vec::new();

    // Helper to check for high-risk keywords in rationale strings
    let is_high_risk = |reason: &str| -> bool {
        let lower = reason.to_lowercase();
        lower.contains("reserve") ||
        lower.contains("crosswind") ||
        lower.contains("infeasible") ||
        lower.contains("invalid") ||
        lower.contains("exceeds") ||
        lower.contains("null")
    };

    for pred in predictions {
        let (is_risky, rationale) = match &pred.validation_status {
            crate::mission_contracts::ValidationStatus::Unvalidated { reason } => {
                (is_high_risk(reason), reason.clone())
            }
            crate::mission_contracts::ValidationStatus::Extrapolated { extrapolation_rationale, .. } => {
                (is_high_risk(extrapolation_rationale), extrapolation_rationale.clone())
            }
            _ => (false, String::new()),
        };

        if is_risky {
            // Attempt to map the prediction attribute to a scheduled task/resource
            // For now, we use the attribute as the entity_id. In a fuller implementation,
            // this could be parsed or matched against the schedule's task_ids.
            let entity_id = pred.attribute.0.clone();
            
            // Determine severity based on keyword intensity
            let lower_rationale = rationale.to_lowercase();
            let severity = if lower_rationale.contains("infeasible") || 
                              lower_rationale.contains("exceed") {
                SeverityLevel::Critical
            } else {
                SeverityLevel::High
            };

            triggers.push(ReplanningTrigger {
                trigger_type: TriggerType::PredictiveFailure,
                affected_resource_id: "unmapped".to_string(), // Can be enriched with schedule mapping
                affected_entity_id: Some(entity_id),
                severity,
                rationale,
                suggested_action: "Review prediction inputs, verify sensor data, and consider mission replanning or abort".to_string(),
            });
        }
    }

    triggers
}

// ============================================================================
// STAGE 4: Resource Conflict Resolution
// ============================================================================


/// Resolves temporal overlaps and dependency constraints in a task schedule.
/// Returns a conflict-free schedule with computed start/end times, and any triggers for unresolvable issues.

// ============================================================================
// STAGE 4: Resource Conflict Resolution
// ============================================================================

/// Resolves temporal overlaps and dependency constraints in a task schedule.
/// Returns a conflict-free schedule with computed start/end times, and any triggers for unresolvable issues.
pub fn resolve_resource_conflicts(
    schedule: Vec<crate::mission_model::TaskScheduleEntry>,
) -> (Vec<crate::mission_model::TaskScheduleEntry>, Vec<ReplanningTrigger>) {
    let mut resolved_schedule = Vec::new();
    let mut triggers = Vec::new();
    
    // Trackers for dependency and resource availability
    let mut task_end_times: std::collections::HashMap<String, f64> = std::collections::HashMap::new();
    let mut resource_end_times: std::collections::HashMap<String, f64> = std::collections::HashMap::new();
    let mut resolved_ids: std::collections::HashSet<String> = std::collections::HashSet::new();
    
    // Preserve original index for deterministic fallback sorting
    let mut indexed_remaining: Vec<(usize, crate::mission_model::TaskScheduleEntry)> = 
        schedule.into_iter().enumerate().collect();
    
    while !indexed_remaining.is_empty() {
        // Find all tasks whose dependencies are fully resolved
        let mut ready: Vec<(usize, crate::mission_model::TaskScheduleEntry)> = indexed_remaining.iter()
            .filter(|(_, entry)| {
                entry.dependencies.iter().all(|dep| resolved_ids.contains(dep))
            })
            .cloned()
            .collect();
            
        if ready.is_empty() {
            // Cycle detected or unresolvable dependencies
            triggers.push(ReplanningTrigger {
                trigger_type: TriggerType::ResourceConflict,
                affected_resource_id: "multiple".to_string(),
                affected_entity_id: None,
                severity: SeverityLevel::Critical,
                rationale: "Dependency cycle detected or unresolvable dependencies in schedule".to_string(),
                suggested_action: "Review task dependencies for cycles or missing prerequisite tasks".to_string(),
            });
            break; // Avoid infinite loop
        }
        
        // Sort ready tasks: highest priority first, then original index (deterministic)
        ready.sort_by(|a, b| {
            let prio_a = a.1.priority.unwrap_or(0);
            let prio_b = b.1.priority.unwrap_or(0);
            prio_b.cmp(&prio_a).then_with(|| a.0.cmp(&b.0))
        });
        
        // Extract the highest-priority ready task
        let (orig_idx, mut task) = ready.remove(0);
        indexed_remaining.retain(|(idx, _)| *idx != orig_idx);
        
        // Calculate earliest possible start time
        let mut earliest_start = 0.0;
        
        // 1. Respect dependency completion times
        for dep in &task.dependencies {
            if let Some(&dep_end) = task_end_times.get(dep) {
                if dep_end > earliest_start {
                    earliest_start = dep_end;
                }
            }
        }
        
        // 2. Respect resource availability
        let resource_last_end = resource_end_times.entry(task.resource_id.clone()).or_insert(0.0);
        if *resource_last_end > earliest_start {
            earliest_start = *resource_last_end;
        }
        
        // Assign computed times
        task.start_time_min = Some(earliest_start);
        task.end_time_min = Some(earliest_start + task.estimated_duration_min);
        
        // Update trackers
        task_end_times.insert(task.task_id.clone(), task.end_time_min.unwrap());
        *resource_end_times.get_mut(&task.resource_id).unwrap() = task.end_time_min.unwrap();
        resolved_ids.insert(task.task_id.clone());
        
        resolved_schedule.push(task);
    }
    
    // Handle any tasks that could not be scheduled due to cycles
    for (_, task) in indexed_remaining {
        triggers.push(ReplanningTrigger {
            trigger_type: TriggerType::ResourceConflict,
            affected_resource_id: task.resource_id.clone(),
            affected_entity_id: Some(task.task_id.clone()),
            severity: SeverityLevel::High,
            rationale: format!("Task could not be scheduled due to unmet dependencies: {:?}", task.dependencies),
            suggested_action: "Review and repair task dependency graph".to_string(),
        });
        resolved_schedule.push(task); // Return unscheduled tasks with None times
    }
    
    (resolved_schedule, triggers)
}

// ============================================================================
// STAGE 4: Deadline-Aware Optimization
// ============================================================================

use chrono::{DateTime, Utc};

/// Evaluates if the resolved schedule meets the mission deadline.
/// Returns any deadline violation triggers and the total computed makespan in minutes.
pub fn optimize_schedule(
    schedule: &[crate::mission_model::TaskScheduleEntry],
    mission_start_time: Option<DateTime<Utc>>,
    mission_deadline: Option<DateTime<Utc>>,
) -> (Vec<ReplanningTrigger>, f64) {
    let mut triggers = Vec::new();
    
    // Calculate the total makespan (maximum end time across all tasks)
    let makespan_min = schedule
        .iter()
        .filter_map(|entry| entry.end_time_min)
        .fold(0.0, f64::max);
    
    // Check against deadline if both start time and deadline are provided
    if let (Some(start), Some(deadline)) = (mission_start_time, mission_deadline) {
        let allowed_duration_min = (deadline - start).num_minutes() as f64;
        
        if makespan_min > allowed_duration_min {
            let overrun_min = makespan_min - allowed_duration_min;
            
            triggers.push(ReplanningTrigger {
                trigger_type: TriggerType::DeadlineViolation,
                affected_resource_id: "mission".to_string(),
                affected_entity_id: None,
                severity: SeverityLevel::Critical,
                rationale: format!(
                    "Schedule makespan ({:.2} min) exceeds allowed mission duration ({:.2} min) by {:.2} min",
                    makespan_min, allowed_duration_min, overrun_min
                ),
                suggested_action: "Drop lowest-priority optional tasks, parallelize independent tasks, or request deadline extension".to_string(),
            });
        }
    }
    
    (triggers, makespan_min)
}