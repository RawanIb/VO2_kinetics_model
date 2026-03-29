import warnings
from typing import Dict, Union
import numpy as np

warnings.simplefilter(action='ignore', category=RuntimeWarning)

from source_code.constants import VO2_BASELINE_MODEL_mL_min, AMP_PRIMARY_mL_min, TAU_PRIMARY_sec, SLOPE_SLOW_ml_minsec, \
    TIME_DELAY_SLOW_sec


class ModelingFunction:
    def __init__(self, function=None):
        self.function = function

    def bi_exponential_linear_approx_function(self, time_sec,
                                              parameters: Dict[str, Union[int, float]]):
        vo2_baseline_ml_min = parameters[VO2_BASELINE_MODEL_mL_min]
        amp_primary_ml_min = parameters[AMP_PRIMARY_mL_min]
        tau_primary_sec = parameters[TAU_PRIMARY_sec]
        slope_slow_ml_minsec = parameters[SLOPE_SLOW_ml_minsec]
        timedelay_slow_sec = parameters[TIME_DELAY_SLOW_sec]

        self.function = vo2_baseline_ml_min + amp_primary_ml_min * (1 - np.exp(-time_sec / tau_primary_sec)) * (
                1 - np.heaviside(time_sec - timedelay_slow_sec, 1)) + (
                                slope_slow_ml_minsec * (time_sec - timedelay_slow_sec) + amp_primary_ml_min * (
                                1 - np.exp(-timedelay_slow_sec / tau_primary_sec))) * np.heaviside(
            time_sec - timedelay_slow_sec, 1)
