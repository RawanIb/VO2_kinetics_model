import os
import warnings
from datetime import datetime
from pathlib import Path
import re

import pandas as pd
from matplotlib import pyplot as plt

from source_code.constants import VO2_mL_min, TIMESTAMP, TIME_sec, FILE_NAME, FILE_PATH, SUBJECT, TEST_DATE, \
    PROTOCOL_TYPE, PROTOCOL_REPETITION, TEST_TIME, T_CPET, VO2_CPET, PHASE_CPET, RECOVERY, BASELINE, EXERCISE, \
    ProtocolType, BIRTHDAY, WEIGHT, HEIGHT, AGE, GENDER
from source_code.data_handler.data_handler import DataHandler
from source_code.utils.datetime_util import total_datatime_seconds

RECOVERY_COLOR = 'blue'

EXERCISE_COLOR = 'green'

REST_COLOR = 'red'

ALPHA_LEVEL_PHASES = 0.1

# VO2 kinetics protocol start times
START_DEFAULT_OFFSET_SEC = 3 * 60
START_BASE_OFFSET_SEC = 4 * 60
START_CONT_OFFSET_SEC = 33 * 60
START_INT_OFFSET_SEC = 34 * 60

# Intervention protocol start times
START_INC_BASELINE_OFFSET_SEC = 3 * 60
START_INC_WORKOUT_OFFSET_SEC = 7 * 60
START_INC_INT_RECOVERY_OFFSET_SEC = 27 * 60
START_INC_CONT_RECOVERY_OFFSET_SEC = 26 * 60 - 7


class CPETData(DataHandler):

    def __init__(self, file_path: Path, is_intervention=False):
        self.cpet_file_info = None
        self.parse_cpet_filename(file_path)
        self.is_intervention = is_intervention
        super().__init__(data_df=self.get_raw_data())
        self.log.append(f'CPET data loaded from {self.cpet_file_info[FILE_NAME]}')


    def parse_cpet_filename(self, file_path: Path):
        if not file_path.exists():
            raise FileNotFoundError(f'File {file_path} does not exist')
        filename = os.path.basename(file_path)
        pattern = r'VO2kinetics Subject#(\d+) (\d+) (\w+)#(\d+) BxB_(\d+).xlsx'
        match = re.match(pattern, filename)
        if match:
            if match.group(3) not in [protocol_type.value for protocol_type in ProtocolType]:
                raise ValueError(f'Test type should be one of the following: {ProtocolType}')
            self.cpet_file_info = {('%s' % FILE_NAME): filename,
                                   ('%s' % FILE_PATH): file_path,
                                   ('%s' % SUBJECT): match.group(1),
                                   ('%s' % TEST_DATE): datetime.strptime(match.group(2), '%Y%m%d').date(),
                                   ('%s' % PROTOCOL_TYPE): ProtocolType(match.group(3)),
                                   ('%s' % PROTOCOL_REPETITION): match.group(4),
                                   ('%s' % TEST_TIME): match.group(5)}
        else:
            raise ValueError(f'Filename does not match the expected pattern\n filename={filename}')

    def get_raw_data(self):
        self.load_data_from_excel()
        return self.raw_data

    def load_data_from_excel(self):
        if self.cpet_file_info is None:
            raise ValueError('CPET file info is not set')

        file_df = pd.read_excel(self.cpet_file_info[('%s' % FILE_PATH)])

        # Load subject info from the file
        id1_col = file_df.iloc[:, 0]
        id2_col = file_df.iloc[:, 1]
        self.cpet_file_info[GENDER] = id2_col[id1_col == GENDER].values[0]
        self.cpet_file_info[AGE] = id2_col[id1_col == AGE].values[0]
        self.cpet_file_info[HEIGHT] = id2_col[id1_col == HEIGHT].values[0]
        self.cpet_file_info[WEIGHT] = id2_col[id1_col == WEIGHT].values[0]
        self.cpet_file_info[BIRTHDAY] = id2_col[id1_col == BIRTHDAY].values[0]

        # Load relevant data_df from the file (without recovery phase)
        vo2_bxb_df = file_df[[T_CPET, VO2_CPET, PHASE_CPET]].iloc[2:].reset_index(drop=True)
        last_recovery_index = vo2_bxb_df[vo2_bxb_df[PHASE_CPET] == RECOVERY].index[-1]
        vo2_bxb_df = vo2_bxb_df.iloc[:last_recovery_index + 1]

        # Add the date to the time column
        vo2_bxb_df[T_CPET] = vo2_bxb_df[T_CPET].apply(lambda x: datetime.combine(self.cpet_file_info[TEST_DATE], x))
        vo2_bxb_df.rename(columns={T_CPET: TIMESTAMP, VO2_CPET: VO2_mL_min}, inplace=True)

        vo2_bxb_df[TIME_sec] = vo2_bxb_df[TIMESTAMP].apply(lambda x: total_datatime_seconds(x.time()))

        # Extract the relevant rows and time_sec
        vo2_kinetics_bxb_df = self.extract_vo2_protocol_rows_and_time_sec(vo2_bxb_df.copy())
        if vo2_kinetics_bxb_df.empty:
            raise ValueError(f'No data was loaded from the file: {self.cpet_file_info[FILE_NAME]}')
        self.raw_data = vo2_kinetics_bxb_df

        if self.is_intervention:
            vo2_inc_df = self.extract_vo2_intervention_rows_and_time_sec(vo2_bxb_df.copy())
            if not vo2_inc_df.empty:
                self.raw_inc_data = vo2_inc_df

    def extract_vo2_protocol_rows_and_time_sec(self, vo2_bxb_df):
        """
         Baseline times [min]:
            Baseline of the model: 04:00 - 07:00
            Exercise for modeling: 07:00 - start of RECOVERY phase
            Recovery:  RECOVERY phase (3min)
         Cont times [min]:
            Baseline of the model: 33:00 - 36:00
            Exercise for modeling: 36:00 - start of RECOVERY phase
            Recovery: RECOVERY phase (3min)
         Int times [min]:
            Baseline of the model: 34:00 - 37:00
            Exercise for modeling: 37:00 - start of RECOVERY phase
            Recovery: RECOVERY phase (3min)
        """
        start_test_offset = START_DEFAULT_OFFSET_SEC
        if self.cpet_file_info[PROTOCOL_TYPE] == ProtocolType.BASE:
            start_test_time_sec = START_BASE_OFFSET_SEC
        elif self.cpet_file_info[PROTOCOL_TYPE] == ProtocolType.CONT:
            start_test_time_sec = START_CONT_OFFSET_SEC
        elif self.cpet_file_info[PROTOCOL_TYPE] == ProtocolType.INT:
            start_test_time_sec = START_INT_OFFSET_SEC
        else:
            return pd.DataFrame()

        vo2_bxb_df = vo2_bxb_df[(vo2_bxb_df[TIME_sec] >= start_test_time_sec)].reset_index(drop=True)
        vo2_bxb_df[TIME_sec] = vo2_bxb_df[TIME_sec] - start_test_time_sec - start_test_offset

        vo2_bxb_df[PHASE_CPET] = vo2_bxb_df.apply(lambda x: BASELINE if x[TIME_sec] < 0 else x[PHASE_CPET], axis=1)

        return vo2_bxb_df

    @staticmethod
    def extract_inc_phase_df(df: pd.DataFrame, phase_name: str, start_time_sec: int, end_time_sec: int):
        phase_df = df[(df[TIME_sec] >= start_time_sec) & (df[TIME_sec] <= end_time_sec)].reset_index(drop=True)
        phase_df[PHASE_CPET] = phase_name
        return phase_df

    def extract_vo2_intervention_rows_and_time_sec(self, vo2_bxb_df):
        if self.cpet_file_info[PROTOCOL_TYPE] == ProtocolType.CONT:
            START_RECOVERY_SEC = START_INC_CONT_RECOVERY_OFFSET_SEC - 1
        elif self.cpet_file_info[PROTOCOL_TYPE] == ProtocolType.INT:
            START_RECOVERY_SEC = START_INC_INT_RECOVERY_OFFSET_SEC - 1
        else:
            # raise warning
            warnings.warn(f'Protocol type {self.cpet_file_info[PROTOCOL_TYPE]} does not have intervention data')
            return pd.DataFrame()

        # extract baseline phase
        baseline_df = self.extract_inc_phase_df(df=vo2_bxb_df,
                                                phase_name=BASELINE,
                                                start_time_sec=START_INC_BASELINE_OFFSET_SEC,
                                                end_time_sec=START_INC_WORKOUT_OFFSET_SEC - 1)
        baseline_df.reset_index(drop=True, inplace=True)

        # extract workout phase
        workout_df = self.extract_inc_phase_df(df=vo2_bxb_df,
                                               phase_name=EXERCISE,
                                               start_time_sec=START_INC_WORKOUT_OFFSET_SEC,
                                               end_time_sec=START_RECOVERY_SEC - 1)
        workout_df.reset_index(drop=True, inplace=True)

        # extract recovery phase
        recovery_df = self.extract_inc_phase_df(df=vo2_bxb_df,
                                                phase_name=RECOVERY,
                                                start_time_sec=START_RECOVERY_SEC,
                                                end_time_sec=START_RECOVERY_SEC + 3 * 60)
        recovery_df.reset_index(drop=True, inplace=True)

        vo2_inc_df = pd.concat([baseline_df, workout_df, recovery_df])
        vo2_inc_df.reset_index(drop=True, inplace=True)
        return vo2_inc_df

    def plot_data_phases(self, data_df, plot_phases=True, save_fig_path=None):
        phase = data_df[PHASE_CPET]
        time_sec = data_df[TIME_sec]

        plt.plot(data_df[TIME_sec], data_df[VO2_mL_min], 'o')
        if plot_phases:
            alpha = ALPHA_LEVEL_PHASES
            rest_phase_start_end = time_sec[phase == BASELINE].iloc[0], time_sec[phase == BASELINE].iloc[-1]
            exercise_phase_start_end = time_sec[phase == EXERCISE].iloc[0], time_sec[phase == EXERCISE].iloc[-1]
            recovery_phase_start_end = time_sec[phase == RECOVERY].iloc[0], time_sec[phase == RECOVERY].iloc[-1]
            plt.axvspan(rest_phase_start_end[0], rest_phase_start_end[1], color=REST_COLOR, alpha=alpha)
            plt.axvspan(exercise_phase_start_end[0], exercise_phase_start_end[1], color=EXERCISE_COLOR, alpha=alpha)
            plt.axvspan(recovery_phase_start_end[0], recovery_phase_start_end[1], color=RECOVERY_COLOR, alpha=alpha)
        plt.xlabel('Time [sec]')
        plt.ylabel('VO2_CPET [mL/min]')
        plt.title(
            f'VO2 vs Time - Subject {self.cpet_file_info[SUBJECT]} - Protocol {self.cpet_file_info[PROTOCOL_TYPE].value}')
        if save_fig_path is not None:
            plt.savefig(save_fig_path)
        else:
            plt.savefig(f'VO2 vs Time - {self.cpet_file_info[FILE_NAME]}.png')


if __name__ == "__main__":
    file_path = Path('../../example_data/subject1/VO2kinetics Subject#1 20231130 Base#1 BxB_20231130090505.xlsx')
    data_source = CPETData(file_path)
    print(data_source.raw_data.head())
    data_source.plot_data_phases(data_df=data_source.raw_data, plot_phases=True)
