import pickle
from pathlib import Path

from matplotlib import pyplot as plt
from source_code.constants import ProtocolType, TIME_sec, PHASE_CPET, RECOVERY, VO2_mL_min, TIME_DELAY_SLOW_sec

results_folder = Path('results')
with open(results_folder / 'subjects_int_cont_data.pkl', 'rb') as f:
    subjects_int_cont_data = pickle.load(f)

paper_figures_path = results_folder / 'paper_figures'
paper_figures_path.mkdir(parents=True, exist_ok=True)

protocol_styles = {
    ProtocolType.CONT: {'color': 'tab:blue', 'markerfacecolor': 'tab:blue',
                        'markeredgecolor': 'tab:blue', 'linestyle': '-'},
    ProtocolType.INT: {'color': 'tab:orange', 'markerfacecolor': 'white',
                       'markeredgecolor': 'tab:orange', 'linestyle': '--'},
}

def crop_df(df, start_time, end_time):
    return df[(df[TIME_sec] >= start_time) & (df[TIME_sec] <= end_time)].reset_index(drop=True)

for subject_name, protocols_data in subjects_int_cont_data.items():
    plt.figure()
    for protocol_name, cpet_reps_datahandlers in protocols_data.items():
        if protocol_name == ProtocolType.BASE:
            continue

        optimal_params = cpet_reps_datahandlers.data_modeler.get_modeled_parameters()

        process_data = cpet_reps_datahandlers.process_data
        recovery_data = process_data[process_data[PHASE_CPET] == RECOVERY]
        start_crop_time = - 120
        end_crop_time = recovery_data[TIME_sec].iloc[0]
        exercise_data = crop_df(process_data, start_crop_time, end_crop_time)
        modeled_df = cpet_reps_datahandlers.data_modeler.modeled_df
        exercise_modeled_df = crop_df(modeled_df, start_crop_time, end_crop_time)

        style = protocol_styles[protocol_name]
        plt.plot(exercise_data[TIME_sec], exercise_data[VO2_mL_min],
                 marker='o', markersize=4,
                 markerfacecolor=style['markerfacecolor'], markeredgecolor=style['markeredgecolor'],
                 linestyle='None', color=style['color'],
                 alpha=0.8)
        plt.plot(exercise_modeled_df[TIME_sec], exercise_modeled_df[VO2_mL_min],
                 label=protocol_name.value.upper(), color=style['color'], linestyle=style['linestyle'])

        time_delay_slow = optimal_params[TIME_DELAY_SLOW_sec]
        slow_df = exercise_modeled_df[exercise_modeled_df[TIME_sec] >= time_delay_slow]

        # plt.fill_between(x=slow_df[TIME_sec],
        #                  y1=slow_df[VO2_mL_min],
        #                  y2=slow_df[VO2_mL_min].iloc[0],
        #                  color=protocol_colors[protocol_name], alpha=0.5)

    plt.xlabel('Time [sec]')
    plt.ylabel('VO2 [mL/min]')
    plt.legend(loc='lower right', frameon=False)
    plt.savefig(paper_figures_path / f"VO2 kinetics for subject {subject_name}.png")
