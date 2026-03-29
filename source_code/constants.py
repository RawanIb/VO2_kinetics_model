from enum import Enum

VO2_BASELINE_MODEL_mL_min = 'vo2_baseline_model_ml_min'
VO2_BASELINE_MANUAL_mL_min = 'vo2_baseline_manual_ml_min'
AMP_PRIMARY_mL_min = 'amp_primary_ml_min'
TAU_PRIMARY_sec = 'tau_primary_sec'
SLOPE_SLOW_ml_minsec = 'slope_slow_ml_minsec'
TIME_DELAY_PRIM_sec = 'time_delay_prim_sec'
TIME_DELAY_SLOW_sec = 'time_delay_slow_sec'
AMP_PRIME_MANUAL_mL_min = 'amp_prime_manual_ml_min'
AMP_PRIME_MODEL_mL_min= 'amp_prime_model_ml_min'
TAU_X4_sec = 'tau_x4_sec'
EXERCISE_DURATION_sec = 'exercise_duration_sec'
PEAK_VO2_MANUAL_mL_min = 'peak_vo2_manual_ml_min'
PEAK_VO2_MODEL_mL_min = 'peak_vo2_model_ml_min'
AUC_PHASE3_mL = 'auc_phase3_mL'
EPOC_mL = 'epoc_mL'
O2_DEFICIT_mL = 'o2_deficit_mL'

TIMESTAMP = 'timestamp'
TIME_sec = 'time_sec'
VO2_mL_min = 'vo2_ml_min'

RAW_DATA = 'raw_data'


def CLEAN_DATA_TYPE(window_size: int, threshold: float) -> str:
    return f'clean_data_window-size_{window_size}_threshold_{threshold}'


# CPET data_df columns names
BASELINE = 'BASELINE'
EXERCISE = 'EXERCISE'
RECOVERY = 'RECOVERY'
T_CPET = 't'
VO2_CPET = 'VO2'
PHASE_CPET = 'Phase'
GENDER = 'Gender'
AGE = 'Age'
HEIGHT = 'Height (cm)'
WEIGHT = 'Weight (kg)'
BIRTHDAY = 'D.O.B.'


class ProtocolType(Enum):
    BASE = 'Base'
    CONT = 'Cont'
    INT = 'Int'


# File info headers
FILE_PATH = 'file_path'
FILE_NAME = 'file_name'
SUBJECT = 'Subject'
TEST_DATE = 'test_date'
PROTOCOL_TYPE = 'protocol_type'
PROTOCOL_REPETITION = 'protocol_repetition'
TEST_TIME = 'test_time'

# Report table headers
MODEL_REPORT_TABLE_HEADERS = \
    [
        SUBJECT,
        WEIGHT,
        HEIGHT,
        AGE,
        PROTOCOL_TYPE,
        PROTOCOL_REPETITION,
        EXERCISE_DURATION_sec,
        VO2_BASELINE_MODEL_mL_min,
        VO2_BASELINE_MANUAL_mL_min,
        TAU_PRIMARY_sec,
        AMP_PRIMARY_mL_min,
        TIME_DELAY_PRIM_sec,
        SLOPE_SLOW_ml_minsec,
        PEAK_VO2_MANUAL_mL_min,
        PEAK_VO2_MODEL_mL_min,
        AMP_PRIME_MANUAL_mL_min,
        AMP_PRIME_MODEL_mL_min,
        TIME_DELAY_SLOW_sec,
        TAU_X4_sec,
        AUC_PHASE3_mL,
        EPOC_mL,
        O2_DEFICIT_mL,
    ]

AUC_INTERVENTION_mL = 'auc_intervention_mL'
END_RECOVERY_VO2_mL_min = 'end_recovery_vo2_ml_min'

# Report table headers
INTERVENTION_REPORT_TABLE_HEADERS = \
    [
        SUBJECT,
        WEIGHT,
        HEIGHT,
        AGE,
        PROTOCOL_TYPE,
        PROTOCOL_REPETITION,
        VO2_BASELINE_MANUAL_mL_min,
        PEAK_VO2_MANUAL_mL_min,
        AUC_INTERVENTION_mL,
        EPOC_mL,
        END_RECOVERY_VO2_mL_min
    ]
