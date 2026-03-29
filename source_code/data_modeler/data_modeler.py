from typing import Dict, Union
import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution

from source_code.constants import TIME_sec, VO2_mL_min, VO2_BASELINE_MANUAL_mL_min, TIME_DELAY_SLOW_sec, \
    SLOPE_SLOW_ml_minsec, \
    TAU_PRIMARY_sec, AMP_PRIMARY_mL_min, VO2_BASELINE_MODEL_mL_min, AMP_PRIME_MANUAL_mL_min, TAU_X4_sec, \
    EXERCISE_DURATION_sec, \
    TIME_DELAY_PRIM_sec, PEAK_VO2_MANUAL_mL_min, AUC_PHASE3_mL, EPOC_mL, O2_DEFICIT_mL, AMP_PRIME_MODEL_mL_min, \
    PEAK_VO2_MODEL_mL_min
from source_code.data_handler.cpet_data import PHASE_CPET, EXERCISE, RECOVERY
from source_code.data_handler.data_handler import DataHandler
from source_code.data_modeler.modeling_function import ModelingFunction

DIFFERENTIAL_EVOLUTION = 'differential_evolution'


class DataModeler:
    def __init__(self, data_handler: DataHandler,
                 modeling_function: ModelingFunction,
                 ignore_cp_phase_sec: float = 20,
                 optimize_type: str = DIFFERENTIAL_EVOLUTION):
        self.modeled_df = None
        self.data_handler = data_handler
        process_data = data_handler.process_data
        self.process_data = process_data.copy()
        if PHASE_CPET in process_data.columns:
            self.data_for_model = process_data[(process_data[PHASE_CPET] == EXERCISE)].reset_index(drop=True)
        else:
            self.data_for_model = process_data.copy()
        self.data_for_model = self.data_for_model[self.data_for_model[TIME_sec] >= ignore_cp_phase_sec]
        self.ignore_cp_phase_sec = ignore_cp_phase_sec
        self.modeling_function = modeling_function
        self.optimize_type = optimize_type

    def get_modeled_parameters(self, bounds: Dict[str, Union[int, float]] = None) -> Dict[str, float]:
        process_data = self.process_data

        vo2_avg_baseline_ml_min = process_data[(process_data[TIME_sec] >= -60) & (process_data[TIME_sec] < 0)][
            VO2_mL_min].mean()

        exercise_duration_sec = self.data_for_model[TIME_sec].iloc[-1]

        if bounds is None:
            bounds = {VO2_BASELINE_MODEL_mL_min: (vo2_avg_baseline_ml_min - 100, vo2_avg_baseline_ml_min + 1000),
                      AMP_PRIMARY_mL_min: (0, 5000),
                      TAU_PRIMARY_sec: (0, 100),
                      SLOPE_SLOW_ml_minsec: (0, 10),
                      TIME_DELAY_SLOW_sec: (100, exercise_duration_sec)}

        optimal_params = self.optimize_parameters(bounds)
        optimal_params[VO2_BASELINE_MANUAL_mL_min] = vo2_avg_baseline_ml_min
        optimal_params[EXERCISE_DURATION_sec] = exercise_duration_sec

        optimal_params[PEAK_VO2_MANUAL_mL_min] = \
            self.data_for_model[(optimal_params[EXERCISE_DURATION_sec] - 30 <= self.data_for_model[TIME_sec])][
                VO2_mL_min].mean()
        optimal_params[AMP_PRIME_MANUAL_mL_min] = optimal_params[PEAK_VO2_MANUAL_mL_min] - optimal_params[AMP_PRIMARY_mL_min] - \
                                                  optimal_params[VO2_BASELINE_MANUAL_mL_min]

        optimal_params[TAU_X4_sec] = optimal_params[TAU_PRIMARY_sec] * 4
        optimal_params[TIME_DELAY_PRIM_sec] = self.ignore_cp_phase_sec

        x1 = optimal_params[TIME_DELAY_SLOW_sec]
        x2 = optimal_params[EXERCISE_DURATION_sec]
        y1 = self.modeled_df[self.modeled_df[TIME_sec] >= x1][VO2_mL_min].values[0]
        y2 = self.modeled_df[self.modeled_df[TIME_sec] >= x2][VO2_mL_min].values[0]
        optimal_params[AMP_PRIME_MODEL_mL_min] = y2 - y1
        optimal_params[PEAK_VO2_MODEL_mL_min] = y2
        optimal_params[AUC_PHASE3_mL] = 0.5 * (x2 - x1) * (y2 - y1) / 60

        first_recovery_row_index = process_data[(process_data[PHASE_CPET] == RECOVERY)].index[0]
        recovery_data = process_data[first_recovery_row_index:].reset_index(drop=True)
        optimal_params[EPOC_mL] = np.trapezoid(y=recovery_data[VO2_mL_min] - optimal_params[VO2_BASELINE_MANUAL_mL_min],
                                               x=recovery_data[TIME_sec] / 60)

        optimal_params[O2_DEFICIT_mL] = optimal_params[TAU_PRIMARY_sec] * optimal_params[AMP_PRIMARY_mL_min] / 60 + \
                                        optimal_params[AUC_PHASE3_mL]

        return optimal_params

    def optimize_parameters(self,
                            bounds: Dict[str, Union[int, float]],
                            maxiter: int = 5000,
                            popsize: int = 10) -> Dict[str, float]:

        time_sec = self.data_for_model[TIME_sec]
        vo2_data_ml_min = self.data_for_model[VO2_mL_min]
        modeling_function = self.modeling_function
        parameters_names = bounds.keys()

        if self.optimize_type == DIFFERENTIAL_EVOLUTION:
            result = differential_evolution(error_function, list(bounds.values()),
                                            args=(parameters_names, time_sec, vo2_data_ml_min, modeling_function),
                                            maxiter=maxiter,
                                            popsize=popsize,
                                            seed=42)
            optimal_params = dict(zip(bounds.keys(), result.x))
            modeling_function.bi_exponential_linear_approx_function(time_sec, optimal_params)
            modeled_vo2 = modeling_function.function
            self.modeled_df = pd.DataFrame({TIME_sec: time_sec,
                                            VO2_mL_min: modeled_vo2})
            return optimal_params
        else:
            raise ValueError(f"Unsupported optimization type: {self.optimize_type}")


def error_function(parameters_values, parameters_names, time_sec, vo2_data_ml_min, modeling_function):
    parameters = dict(zip(parameters_names, parameters_values))
    modeling_function.bi_exponential_linear_approx_function(time_sec, parameters)
    model_data = modeling_function.function
    return np.sum((model_data - vo2_data_ml_min) ** 2)
