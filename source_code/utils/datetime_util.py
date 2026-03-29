from datetime import datetime


def total_datatime_seconds(datatime_obj: datetime):
    return datatime_obj.hour * 3600 + datatime_obj.minute * 60 + datatime_obj.second
