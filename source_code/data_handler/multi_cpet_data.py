from pathlib import Path
from typing import List

import pandas as pd
from matplotlib import pyplot as plt

from source_code.constants import VO2_mL_min, TIME_sec, TIMESTAMP, SUBJECT, WEIGHT, HEIGHT, AGE
from source_code.data_handler.cpet_data import CPETData, PROTOCOL_TYPE, PROTOCOL_REPETITION, ProtocolType, FILE_NAME, \
    PHASE_CPET, EXERCISE, RECOVERY
from source_code.data_handler.multi_data_handler import MultiDataHandler

CROP_TO = 'crop_to'

SHORTEST = 'Shortest'
LONGEST = 'Longest'


class MultiCPETData(MultiDataHandler):
    def __init__(self, data_path_list: List[Path] = None, data_handlers: List[CPETData] = None):
        if data_handlers is None and data_path_list is None:
            raise ValueError('Either data_path_list or data_handlers should be provided')
        if data_handlers is None:
            data_handlers = [CPETData(file_path) for file_path in data_path_list]
        super().__init__(data_handlers=data_handlers)
        self.log.append(f'MultiCPETData created from {len(data_handlers)} CPETData objects')
        self.parse_cpet_files_info()

    def parse_cpet_files_info(self):
        if len(self.data_handlers) == 1:
            protocol_rep = self.data_handlers[0].cpet_file_info[PROTOCOL_REPETITION]
        else:
            protocol_rep = 'Averaged'
        self.cpet_file_info = {('%s' % SUBJECT): self.data_handlers[0].cpet_file_info[SUBJECT],
                               ('%s' % WEIGHT): self.data_handlers[0].cpet_file_info[WEIGHT],
                               ('%s' % HEIGHT): self.data_handlers[0].cpet_file_info[HEIGHT],
                               ('%s' % AGE): self.data_handlers[0].cpet_file_info[AGE],
                               ('%s' % PROTOCOL_TYPE): self.data_handlers[0].cpet_file_info[PROTOCOL_TYPE],
                               ('%s' % PROTOCOL_REPETITION): protocol_rep}

    def processing(self, crop_to=SHORTEST):
        for data_handler in self.data_handlers:
            data_handler.fixed_preprocessing_data()

        self.crop_exercise_to_rep(crop_to=crop_to)
        self.cpet_file_info[CROP_TO] = crop_to

        self.average_data()
        self.log.append(f'Processing applied to {len(self.data_handlers)} CPETData objects')

    def crop_exercise_to_rep(self, crop_to=SHORTEST):
        max_exercise_times = []
        for data_handler in self.data_handlers:
            data_handler.original_data = data_handler.raw_data.copy()
            raw_data = data_handler.raw_data.copy()
            exercise_data = raw_data[raw_data[PHASE_CPET] == EXERCISE]
            max_exercise_times.append(exercise_data[TIME_sec].max())

        min_rep_time_sec = min(max_exercise_times)
        max_rep_time_sec = max(max_exercise_times)
        self.log.append(f'Shortest repetition time is {min_rep_time_sec} seconds')
        self.log.append(f'Longest repetition time is {max_rep_time_sec} seconds')

        if crop_to == SHORTEST:
            target_time_sec = min_rep_time_sec
        elif crop_to == LONGEST:
            target_time_sec = max_rep_time_sec
        else:
            raise ValueError(f'crop_to should be either {SHORTEST} or {LONGEST}')

        for data_handler in self.data_handlers:
            data_handler_process_data = data_handler.process_data.copy()
            not_recovery_data = data_handler_process_data[data_handler_process_data[PHASE_CPET] != RECOVERY]
            max_not_recovery_time = not_recovery_data[TIME_sec].iloc[-1]

            ### Re-offsetting the recovery phase
            recovery_data = data_handler_process_data[data_handler_process_data[PHASE_CPET] == RECOVERY]
            diff_sec = max_not_recovery_time - target_time_sec
            recovery_data.loc[:, TIME_sec] = recovery_data[TIME_sec] - diff_sec
            recovery_data.loc[:, TIMESTAMP] = recovery_data[TIMESTAMP] - pd.Timedelta(seconds=(diff_sec))
            recovery_data.reset_index(drop=True, inplace=True)

            if diff_sec >= 0:
                raw_data_wo_recovery = not_recovery_data[not_recovery_data[TIME_sec] <= target_time_sec]
                raw_data_wo_recovery.reset_index(drop=True, inplace=True)
            else:
                raw_data_wo_recovery = not_recovery_data.copy()
                missing_times = pd.DataFrame({
                    TIMESTAMP: pd.date_range(start=raw_data_wo_recovery[TIMESTAMP].iloc[-1] + pd.Timedelta(seconds=1),
                                             end=raw_data_wo_recovery[TIMESTAMP].iloc[-1] + pd.Timedelta(
                                                 seconds=abs(int(diff_sec)))
                                             , freq='S'),
                    TIME_sec: range(int(max_not_recovery_time) + 1, int(target_time_sec) + 1),
                    PHASE_CPET: EXERCISE
                })

                raw_data_wo_recovery = pd.concat([raw_data_wo_recovery, missing_times], ignore_index=True)

            cropped_process_data = pd.concat([raw_data_wo_recovery, recovery_data]).reset_index(drop=True)
            data_handler.process_data = cropped_process_data


if __name__ == '__main__':
    data_folder = Path('../../example_data/subject1/')
    data_path_list = [file_path for file_path in data_folder.iterdir() if ProtocolType.CONT.value in file_path.name]
    base_datahandlergroup = MultiCPETData(data_path_list)
    base_datahandlergroup.processing()
    print(base_datahandlergroup.log)
    print(base_datahandlergroup.process_data)
    print(base_datahandlergroup.raw_data)
    for data_handler in base_datahandlergroup.data_handlers:
        plt.plot(data_handler.process_data[TIME_sec], data_handler.process_data[VO2_mL_min],
                 marker='o', linestyle='None',
                 label=f'{data_handler.cpet_file_info[PROTOCOL_TYPE].value}, rep = {data_handler.cpet_file_info[PROTOCOL_REPETITION]}')

    plt.plot(base_datahandlergroup.process_data[TIME_sec],
             base_datahandlergroup.process_data[VO2_mL_min],
             marker='o', linestyle='None',
             label='Averaged data_for_model', color='black', linewidth=2)
    plt.legend()
