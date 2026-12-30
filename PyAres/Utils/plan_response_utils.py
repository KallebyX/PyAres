from ares_datamodel.planning import plan_pb2
from ..Planning import PlanResponse, Plan
from ..Planning.planner_models import ObjectiveStatus
from ..Models import Outcome
from . import ares_objective_status_utils, ares_outcome_utils, planning_param_utils

def proto_plan_response_to_python(proto_response: plan_pb2.PlanningResponse) -> PlanResponse:
  # PlanningResponse carries a batch of plans plus a top-level
  # objective_status; the legacy top-level planned_parameters /
  # planning_outcome / error_string fields are reserved in ares-datamodel.
  # PlanResponse is the single-plan view, so it reflects the first plan.
  first_plan = proto_response.plans[0] if len(proto_response.plans) > 0 else None

  param_names = []
  param_values = []

  if first_plan is not None:
    for param in first_plan.planned_parameters:
      planned_parameter = planning_param_utils.convert_proto_planned_param_to_proto_planned_param(param)
      param_names.append(planned_parameter.parameter_name)
      param_values.append(planned_parameter.parameter_value)

  return PlanResponse(
    param_names,
    param_values,
    outcome=(
      ares_outcome_utils.proto_ares_outcome_to_python_ares_outcome(first_plan.planning_outcome)
      if first_plan is not None else Outcome.UNSPECIFIED_OUTCOME
    ),
    error_string=first_plan.error_string if first_plan is not None else "",
    objective_status=ares_objective_status_utils.proto_ares_outcome_to_python_ares_outcome(
      proto_response.objective_status
    ),
  )

def aggregate_objective_status(plans: list[Plan]) -> ObjectiveStatus:
  """
  Collapse the per-plan objective statuses of a batch into the single
  PlanningResponse.objective_status. A terminal status reported by any
  plan in the batch wins, so planner-led stopping still triggers when
  only part of the batch reports it: OBJECTIVE_ACHIEVED first, then
  OBJECTIVE_FAILED, then OBJECTIVE_UNACHIEVED.
  """
  statuses = {plan.objective_status for plan in plans}
  for status in (
    ObjectiveStatus.OBJECTIVE_ACHIEVED,
    ObjectiveStatus.OBJECTIVE_FAILED,
    ObjectiveStatus.OBJECTIVE_UNACHIEVED,
  ):
    if status in statuses:
      return status
  return ObjectiveStatus.OBJECTIVE_STATUS_UNSPECIFIED

def python_plan_to_proto_plan(python_plan: Plan) -> plan_pb2.Plan:
  proto_plan = plan_pb2.Plan()
  proto_plan.planned_parameters.extend(planning_param_utils.convert_python_planned_param_to_proto_planned_param(p) for p in python_plan.planned_parameters)
  proto_plan.planning_outcome = ares_outcome_utils.python_ares_outcome_to_proto_ares_outcome(python_plan.outcome)
  proto_plan.error_string = python_plan.error_string

  return proto_plan