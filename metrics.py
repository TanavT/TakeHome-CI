import os
import pandas as pd
from extract_metrics import build_metrics


def load_metrics():
    if not os.path.exists("annual_metrics.csv") or not os.path.exists("quarterly_metrics.csv"):
        build_metrics()

    annual_df = pd.read_csv("annual_metrics.csv")
    quarterly_df = pd.read_csv("quarterly_metrics.csv")

    return annual_df, quarterly_df