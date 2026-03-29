from datetime import datetime
from typing import Optional
import pandas as pd
from source_code.constants import VO2_mL_min, TIME_sec, RAW_DATA, CLEAN_DATA_TYPE, TIMESTAMP, PHASE_CPET
from source_code.utils.datetime_util import total_datatime_seconds

STANDARD_DF_COLUMNS = [TIMESTAMP, TIME_sec, VO2_mL_min]


class DataHandler:
    def __init__(self,
                 data_df: Optional[pd.DataFrame] = None,  # df columns TIME_sec and VO2_mL_min
                 data_type: str = RAW_DATA,
                 timestamp_0sec: Optional[datetime] = None,
                 time_0sec: float = 0):
        self.log = []
        if timestamp_0sec is None:
            timestamp_0sec = datetime.now()
        self.raw_data = self.standardize_data_df(data_df=data_df.copy(),
                                                 timestamp_0sec=timestamp_0sec,
                                                 time_0sec=time_0sec) if data_df is not None else None
        self.data_type = data_type
        self.process_data = None

    def get_raw_data(self):
        return self.raw_data

    def cleaning(self, window_size: int,
                 threshold: float = 4,
                 data_df: Optional[pd.DataFrame] = None):
        if data_df is None:
            data_df = self.raw_data

        data_df = self.standardize_data_df(data_df)

        rolling_df = data_df[VO2_mL_min].rolling(window=window_size,
                                                 min_periods=1,
                                                 center=True)
        rolling_df_mean = rolling_df.mean()
        rolling_df_std = rolling_df.std()

        upper_bound = rolling_df_mean + threshold * rolling_df_std
        lower_bound = rolling_df_mean - threshold * rolling_df_std

        mask = (data_df[VO2_mL_min] <= upper_bound) & (data_df[VO2_mL_min] >= lower_bound)
        processed_data = data_df[mask].reset_index(drop=True)
        self.process_data = self.standardize_data_df(processed_data)
        self.data_type = CLEAN_DATA_TYPE(window_size, threshold)

    def interpolate_to_1sec(self,
                            data_df: Optional[pd.DataFrame] = None,
                            # columns (TIME_sec and/or TIMESTAMP) and VO2_mL_min
                            data_type: str = None):
        if data_df is None:  # default is last processed data
            data_df = self.process_data
            data_type = self.data_type

        data_df = self.standardize_data_df(data_df)

        time_sec_start = data_df[TIME_sec].iloc[0]
        data_df.drop(columns=[TIME_sec], inplace=True)
        data_df[TIMESTAMP] = data_df[TIMESTAMP].dt.round('1S')
        data_df.drop_duplicates(subset=TIMESTAMP, inplace=True, keep='first')
        data_df[VO2_mL_min].interpolate(method='linear', inplace=True)

        df_interpolated = data_df.set_index([TIMESTAMP]).resample('1S').interpolate(method='linear')
        df_interpolated.reset_index(inplace=True)
        df_interpolated[TIME_sec] = df_interpolated[TIMESTAMP].apply(lambda x: total_datatime_seconds(x))
        df_interpolated[TIME_sec] = df_interpolated[TIME_sec] - df_interpolated[TIME_sec].iloc[0] + time_sec_start
        df_interpolated = self.standardize_data_df(df_interpolated)

        if PHASE_CPET in df_interpolated.columns:
            df_interpolated[PHASE_CPET].fillna(method='ffill', inplace=True)

        self.process_data = df_interpolated
        self.data_type = f'{data_type}_interpolated'

    def standardize_data_df(self, data_df: pd.DataFrame,
                            timestamp_0sec: Optional[datetime] = datetime.now(),
                            time_0sec: float = 0):
        """
        Standardize the data_df to have the right columns names, sort and cpet_data types
        The standard columns:
            * TIMESTAMP - datetime64
            * TIME_sec - float
            * VO2_mL_min - float
            (other columns will be after the standard columns)
        """
        if VO2_mL_min not in data_df.columns:
            raise KeyError(f'{VO2_mL_min} column not found in data_df')

        if TIME_sec not in data_df.columns:
            data_df[TIME_sec] = data_df[TIMESTAMP].apply(lambda x: total_datatime_seconds(x.time()))
            data_df[TIME_sec] = data_df[TIME_sec] - data_df[TIME_sec].iloc[0] - time_0sec
            self.log.append(f'Added {TIME_sec} column to data_df')

        if TIMESTAMP not in data_df.columns:
            data_df[TIMESTAMP] = data_df[TIME_sec].apply(lambda x: timestamp_0sec + pd.Timedelta(seconds=x))
            self.log.append(f'Added {TIMESTAMP} column to data_df')

        additional_columns = [col for col in data_df.columns if col not in STANDARD_DF_COLUMNS]
        data_df = data_df[[TIMESTAMP, TIME_sec, VO2_mL_min] + additional_columns]
        data_df[VO2_mL_min] = data_df[VO2_mL_min].astype(float)
        data_df[TIMESTAMP] = pd.to_datetime(data_df[TIMESTAMP])
        data_df[TIME_sec] = data_df[TIME_sec].astype(float)
        return data_df

    def fixed_preprocessing_data(self, data_df: Optional[pd.DataFrame] = None):
        self.cleaning(window_size=20, threshold=2, data_df=data_df)
        self.cleaning(window_size=5, threshold=4, data_df=self.process_data)
        self.interpolate_to_1sec()
        self.log.append(f'Fixed preprocessing applied: '
                        f'Cleaning 20samples/2std, 5samples/4std, Interpolating to 1sec')