import pandas as pd
from typing import List

from source_code.constants import TIME_sec, VO2_mL_min
from source_code.data_handler.cpet_data import PHASE_CPET
from source_code.data_handler.data_handler import DataHandler


class MultiDataHandler(DataHandler):
    # '''
    #  this class handles multiple DataHandler objects and allow to apply the same methods to all of them
    #  and combine them in a single object by averaging the data_for_model
    # '''

    def __init__(self, data_handlers: List[DataHandler]):
        self.data_handlers = data_handlers
        super().__init__()
        self.log.append(f'MultiDataHandler created from {len(self.data_handlers)} DataHandlers')

    def average_data(self):
        assemble_data = pd.concat([data_handler.process_data[[TIME_sec, VO2_mL_min]]
                                   for data_handler in self.data_handlers])
        # average and ignore nan values
        assemble_data = assemble_data.dropna()
        assemble_data = assemble_data.groupby(TIME_sec).mean().reset_index()

        # make sure all phases are the same
        phases = [data_handler.process_data[PHASE_CPET] for data_handler in self.data_handlers]
        # assert all(phases[0] == phase for phase in phases)
        assemble_data[PHASE_CPET] = phases[0]
        self.process_data = assemble_data
        self.data_type = f'{self.data_handlers[0].data_type}_averaged'

    def processing(self):
        raise NotImplementedError('Method processing not implemented in MultiDataHandler class, '
                                  'please implement it in a subclass')
