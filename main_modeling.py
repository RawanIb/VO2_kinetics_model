import re
import warnings
from copy import deepcopy
from pathlib import Path

import pandas as pd
from matplotlib import pyplot as plt

from source_code.constants import TIME_sec, VO2_mL_min
from source_code.constants import PROTOCOL_TYPE, PROTOCOL_REPETITION, ProtocolType, SUBJECT
from source_code.data_handler.cpet_data import CPETData
from source_code.data_handler.multi_cpet_data import MultiCPETData, CROP_TO, SHORTEST, LONGEST
from source_code.data_modeler.data_modeler import DataModeler
from source_code.data_modeler.modeling_function import ModelingFunction
from source_code.data_modeler.modeling_report import ModelingReport
from source_code.utils.list_util import print_list_vertical
from source_code.utils.paths import clear_directory, sanitize_path_string

warnings.simplefilter(action='ignore', category=FutureWarning)
warnings.simplefilter(action='ignore', category=RuntimeWarning)
modeling_function = ModelingFunction()


def model_report_plot(data_handler, modeling_function, title_str):
    # ----- Modeling the Data Handler ----- #
    multi_cpet_data_modeler = DataModeler(data_handler=data_handler,
                                          modeling_function=modeling_function)

    # ----- Report the Modeling ----- #
    ModelingReport(data_modeler=multi_cpet_data_modeler, report_path=report_csv_filename)

    # ----- Plot the Data Handler and the Model ----- #
    plt.figure()
    plt.plot(data_handler.process_data[TIME_sec],
             data_handler.process_data[VO2_mL_min],
             marker='o', linestyle='None', label='Cleaned Data')
    plt.plot(multi_cpet_data_modeler.modeled_df[TIME_sec],
             multi_cpet_data_modeler.modeled_df[VO2_mL_min], label='Fitted Model Data')
    plt.xlabel('Time [sec]')
    plt.ylabel('VO2 [mL/min]')
    plt.legend()
    plt.title(title_str)

    # remove \n from title_str
    image_filename = sanitize_path_string(title_str)
    plt.savefig(subject_save_figures_folder / f'{image_filename}.png')
    data_handler.data_modeler = multi_cpet_data_modeler
    return data_handler


def model_report_plot_multidata(data_handlers, modeling_function, crop_to=SHORTEST):
    #############################################
    #       Modeling average data (shortest)    #
    #############################################
    cpet_reps_datahandlers = MultiCPETData(data_handlers=data_handlers)
    cpet_reps_datahandlers.processing(crop_to=crop_to)
    cpet_reps_datahandlers.cpet_file_info[PROTOCOL_REPETITION] += f'({cpet_reps_datahandlers.cpet_file_info[CROP_TO]})'
    title_str = f"VO2 kinetics for subject {cpet_reps_datahandlers.cpet_file_info[SUBJECT]}.\n" \
                f"Protocol: {cpet_reps_datahandlers.cpet_file_info[PROTOCOL_TYPE].value} " \
                f"#{cpet_reps_datahandlers.cpet_file_info[PROTOCOL_REPETITION]}."

    print_list_vertical(lst=cpet_reps_datahandlers.log,
                        var_name='cpet_reps_datahandlers.log')
    cpet_reps_datahandlers = model_report_plot(cpet_reps_datahandlers, modeling_function, title_str)

    ######################################################
    #       Plot all repetitions and the average data    #
    ######################################################
    for data_handler in cpet_reps_datahandlers.data_handlers:
        plt.plot(data_handler.process_data[TIME_sec], data_handler.process_data[VO2_mL_min],
                 marker='o', linestyle='None',
                 label=f'{data_handler.cpet_file_info[PROTOCOL_TYPE].value},'
                       f' rep = {data_handler.cpet_file_info[PROTOCOL_REPETITION]}')
    plt.plot(cpet_reps_datahandlers.process_data[TIME_sec],
             cpet_reps_datahandlers.process_data[VO2_mL_min],
             marker='o', linestyle='None',
             label='Averaged data_for_model', color='black', linewidth=2)
    plt.legend()
    mean_plot_title_str = title_str.replace('VO2 kinetics', 'VO2 averaged')
    plt.title(mean_plot_title_str)
    image_filename = sanitize_path_string(mean_plot_title_str)
    plt.savefig(subject_save_figures_folder / f'{image_filename}.png')

    return cpet_reps_datahandlers


def extract_subject_number(folder_name):
    match = re.search(r'subject(\d+)', folder_name, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return float('inf')  # if no match, place it at the end


def save_longest_and_shortest_protocols(report_csv_filename: Path,
                                        report_longest_csv_filename: Path,
                                        report_shortest_csv_filename: Path):
    # Load the report file
    report_df = pd.read_csv(report_csv_filename)

    # Find the rows with the longest and shortest protocols
    longest_protocol_rows = report_df[report_df[PROTOCOL_REPETITION].str.contains(LONGEST)].reset_index(drop=True)
    shortest_protocol_rows = report_df[report_df[PROTOCOL_REPETITION].str.contains(SHORTEST)].reset_index(drop=True)

    # Remove f'{LONGEST}' from the protocol repetition
    longest_protocol_rows[PROTOCOL_REPETITION] = longest_protocol_rows[PROTOCOL_REPETITION].str.replace(
        f'({LONGEST})',
        '')
    shortest_protocol_rows[PROTOCOL_REPETITION] = shortest_protocol_rows[PROTOCOL_REPETITION].str.replace(
        f'({SHORTEST})', '')

    # Save the longest and shortest protocols to separate files
    longest_protocol_rows.to_csv(report_longest_csv_filename, index=False)
    shortest_protocol_rows.to_csv(report_shortest_csv_filename, index=False)


if __name__ == '__main__':
    data_folder = Path('example_data')
    results_folder = Path('results')

    if not results_folder.exists():
        results_folder.mkdir(parents=True)
    else:
        clear_directory(results_folder)

    report_csv_filename = results_folder / 'report_results.csv'
    report_longest_csv_filename = report_csv_filename.with_name(report_csv_filename.stem + '_longest.csv')
    report_shortest_csv_filename = report_csv_filename.with_name(report_csv_filename.stem + '_shortest.csv')

    print(f"Results will be saved to: {results_folder}\n"
          f"Report will be saved to: {report_csv_filename}\n"
          f"Longest protocol report will be saved to: {report_longest_csv_filename}\n"
          f"Shortest protocol report will be saved to: {report_shortest_csv_filename}")

    subjects_folders_list = [file_path for file_path in data_folder.iterdir() if
                             file_path.is_dir() and 'subject' in file_path.name.lower()]
    subjects_folders_list = sorted(subjects_folders_list,
                                   key=lambda x: extract_subject_number(x.name))
    print_list_vertical(lst=subjects_folders_list,
                        var_name='subjects_folders_list')

    subjects_int_cont_data = {}
    for subject_folder in subjects_folders_list:
        subject_save_figures_folder = results_folder / subject_folder.name
        if not subject_save_figures_folder.exists():
            subject_save_figures_folder.mkdir(parents=True)

        subjects_int_cont_data[subject_folder.name] = {}
        for protocol_type in ProtocolType:
            if protocol_type not in [ProtocolType.CONT, ProtocolType.INT, ProtocolType.BASE]:
                continue
            subject_files_list = [file_path for file_path in subject_folder.iterdir() if
                                  protocol_type.value in file_path.name]

            subject_files_list = sorted(subject_files_list)
            print_list_vertical(lst=subject_files_list,
                                var_name='subject_files_list')

            if not subject_files_list:
                continue

            #########################################
            #       Modeling for each repetition    #
            #########################################
            data_handlers = []
            for data_file in subject_files_list:
                data_handler = CPETData(file_path=data_file, is_intervention=False)
                data_handler.fixed_preprocessing_data()
                data_handlers.append(data_handler)
                title_str = f"VO2 kinetics for subject {data_handler.cpet_file_info[SUBJECT]}.\n" \
                            f"Protocol: {data_handler.cpet_file_info[PROTOCOL_TYPE].value} " \
                            f"#{data_handler.cpet_file_info[PROTOCOL_REPETITION]}."

                model_report_plot(deepcopy(data_handler), modeling_function, title_str)

            #############################################
            #       Modeling average data (shortest)    #
            #############################################
            cpet_reps_datahandlers = model_report_plot_multidata(deepcopy(data_handlers), modeling_function,
                                                                 crop_to=SHORTEST)
            subjects_int_cont_data[subject_folder.name][protocol_type] = cpet_reps_datahandlers

            #############################################
            #       Modeling average data (longest)    #
            #############################################
            # cpet_reps_datahandlers_long=model_report_plot_multidata(deepcopy(data_handlers), modeling_function, crop_to=LONGEST)

        # Save the longest and shortest protocols to separate files
        save_longest_and_shortest_protocols(report_csv_filename=report_csv_filename,
                                            report_longest_csv_filename=report_longest_csv_filename,
                                            report_shortest_csv_filename=report_shortest_csv_filename)

    ## save subjects_int_cont_data to a pickle file
    import pickle

    with open(results_folder / 'subjects_int_cont_data.pkl', 'wb') as f:
        pickle.dump(subjects_int_cont_data, f)
