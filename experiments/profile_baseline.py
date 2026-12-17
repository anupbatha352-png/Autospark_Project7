"""Run in a separate environment with YData Profiling and Pandas installed."""
import io, json, sys
from importlib.metadata import version
from pathlib import Path
from cases import inputs
import pandas as pd
from ydata_profiling import ProfileReport

def measure(data):
    frame = pd.read_csv(io.BytesIO(data))
    desc = ProfileReport(frame, minimal=True, duplicates={"head":10}, progress_bar=False, pool_size=1).get_description()
    return [int(desc.table[key]) for key in ('n','n_var','n_cells_missing','n_duplicates')]

if __name__ == '__main__':
    result = {'ydata': version('ydata-profiling'), 'pandas': pd.__version__,
              'values': {case: measure(data) for case, data in inputs()}}
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
