## class that report the modeling results and other parameters e.g:
# - A' is [(mean of last 30sec of the test) - A_p]. (A_p is the amplitude of the primary component)
# - 4* tau until TD (time of being pesudo-SS) ~98% of A_p.
from pathlib import Path

from source_code.constants import TIME_sec, VO2_mL_min, AMP_PRIMARY_mL_min, TAU_PRIMARY_sec, MODEL_REPORT_TABLE_HEADERS
from source_code.data_handler.data_handler import DataHandler
from source_code.data_modeler.data_modeler import DataModeler


class ModelingReport:
    def __init__(self,
                 data_modeler: DataModeler,
                 report_path: Path = Path('report_table.csv')):
        self.data_modeler = data_modeler
        self.optimal_params = self.data_modeler.get_modeled_parameters()
        self.report_path = report_path

        if not self.report_path.exists():
            self.create_report()
        self.update_report()

    def create_report(self):
        with open(self.report_path, 'w') as f:
            f.write(','.join(MODEL_REPORT_TABLE_HEADERS) + '\n')

    def update_report(self):
        # report_dict is optimal_params and cpet_file_info
        report_dict = self.data_modeler.data_handler.cpet_file_info
        report_dict.update(self.optimal_params)

        with open(self.report_path, 'a') as f:
            f.write(','.join([str(report_dict[header]) for header in MODEL_REPORT_TABLE_HEADERS]) + '\n')
            f.flush()

