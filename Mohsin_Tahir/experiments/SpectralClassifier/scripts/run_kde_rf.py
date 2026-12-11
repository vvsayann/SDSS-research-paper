import os
import sys
import warnings
from collections import defaultdict
import numpy as np
import pandas as pd
import joblib
import joblib.numpy_pickle as np_pickle

warnings.filterwarnings('ignore')

# Paths
REPO_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(REPO_PATH, 'models')
DEFAULT_DATA_FILE = os.path.join(REPO_PATH, 'data', 'test_sample')
RESULTS_DIR = os.path.join(REPO_PATH, 'results')

FINAL_MODEL_PATH = os.path.join(MODEL_DIR, 'KDE_RF_best_model_17_lines_FINAL.joblib')
MODERN_MODEL_PATH = os.path.join(MODEL_DIR, 'KDE_RF_best_model_17_lines_MODERN.joblib')

SELECTED_LINES = [
    'HeI/4009', 'HeI/4026', 'SiIV/4088', 'SiIV/4116', 'HeI/4121', 'SiII/4130',
    'HeI/4144', 'HeII/4200', 'FeII/4233', 'HeI/4387', 'OII/4416', 'HeI/4471',
    'MgII/4481', 'HeII/4541', 'SiIII/4553', 'OII+CIII/4645', 'HeII/4686'
]

CLASS_NAMES = ['B0', 'B1', 'B2', 'B3-B4', 'B5-B7', 'B8', 'B9', 'O2-O6', 'O7', 'O8', 'O9']

# --- Legacy scikit-learn 0.23.2 -> 1.9+ compatibility patch ---
_orig_read = np_pickle.NumpyArrayWrapper.read
_OLD_NODE_NAMES = (
    'left_child', 'right_child', 'feature', 'threshold',
    'impurity', 'n_node_samples', 'weighted_n_node_samples'
)
_NEW_NODE_DTYPE = np.dtype({
    'names': [
        'left_child', 'right_child', 'feature', 'threshold',
        'impurity', 'n_node_samples', 'weighted_n_node_samples', 'missing_go_to_left'
    ],
    'formats': ['<i8', '<i8', '<i8', '<f8', '<f8', '<i8', '<f8', 'u1'],
    'offsets': [0, 8, 16, 24, 32, 40, 48, 56],
    'itemsize': 64
})


def _patched_numpy_read(self, *args, **kwargs):
    arr = _orig_read(self, *args, **kwargs)
    if arr.dtype.names == _OLD_NODE_NAMES:
        new_arr = np.zeros(arr.shape, dtype=_NEW_NODE_DTYPE)
        for name in _OLD_NODE_NAMES:
            new_arr[name] = arr[name]
        new_arr['missing_go_to_left'] = 1
        return new_arr
    elif arr.ndim == 3 and arr.shape[1:] == (1, 11) and arr.dtype == np.float64:
        sums = arr.sum(axis=2, keepdims=True)
        sums[sums == 0] = 1.0
        return arr / sums
    return arr


def load_kde_rf_model():
    """Load modern KDE-RF model if available; otherwise patch legacy 0.23.2 model and save modern copy."""
    if os.path.exists(MODERN_MODEL_PATH):
        print(f"Loading modern KDE-RF model: {MODERN_MODEL_PATH}")
        return joblib.load(MODERN_MODEL_PATH)

    print(f"Upgrading legacy KDE-RF model (sklearn 0.23.2): {FINAL_MODEL_PATH}")
    np_pickle.NumpyArrayWrapper.read = _patched_numpy_read
    try:
        model = joblib.load(FINAL_MODEL_PATH)
    finally:
        np_pickle.NumpyArrayWrapper.read = _orig_read

    if hasattr(model, 'base_estimator') and not hasattr(model, 'estimator'):
        model.estimator = model.base_estimator
    if hasattr(model, 'base_estimator_') and not hasattr(model, 'estimator_'):
        model.estimator_ = model.base_estimator_
    if not hasattr(model, 'monotonic_cst'):
        model.monotonic_cst = None
    for est in getattr(model, 'estimators_', []):
        if not hasattr(est, 'monotonic_cst'):
            est.monotonic_cst = None

    joblib.dump(model, MODERN_MODEL_PATH)
    print(f"Saved upgraded modern KDE-RF model to: {MODERN_MODEL_PATH}")
    return model


def load_data(filepath):
    unseen_data = defaultdict(dict)
    with open(filepath, 'r') as inf:
        for line in inf:
            if not line.startswith('#'):
                col = line.strip().split(',')
                target_name = col[0]
                spec_line = col[1]
                ew_value = float(col[2])  # Fixed: col[2] is EW (col[3] is EW_err)
                unseen_data[target_name][spec_line] = ew_value

    targets = np.asarray(list(unseen_data.keys()))
    ew_values = np.asarray(
        [[unseen_data[t][line] for line in SELECTED_LINES] for t in targets],
        dtype=np.float64
    )
    return targets, ew_values


def get_confidence_level(max_prob):
    if max_prob >= 0.64:
        return "Strong Candidate"
    elif max_prob >= 0.49:
        return "Good Candidate"
    return "Candidate"


def save_results(filepath, targets, predictions, probabilities):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    rows = []
    for target_id, pred_st, probs in zip(targets, predictions, probabilities):
        max_p = float(np.max(probs))
        total_b = float(np.sum(probs[:7]))   # B0..B9
        total_o = float(np.sum(probs[7:]))   # O2-O6..O9
        row = {
            'ID': target_id,
            'KDE_RF_ST': str(pred_st),
            'Probability': np.round(max_p, 4),
            'Total_O_Prob': np.round(total_o, 4),
            'Total_B_Prob': np.round(total_b, 4),
            'Confidence Level': get_confidence_level(max_p),
        }
        for cls_name, p_val in zip(CLASS_NAMES, probs):
            row[cls_name] = np.round(float(p_val), 4)
        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(filepath, index=False)
    return df


def main():
    data_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DATA_FILE
    if not os.path.isabs(data_file) and not os.path.exists(data_file):
        data_file = os.path.join(REPO_PATH, data_file)
    if not os.path.exists(data_file):
        print(f"Error: Data file not found: {data_file}")
        sys.exit(1)

    dataset_name = os.path.splitext(os.path.basename(data_file))[0]
    output_csv_path = os.path.join(RESULTS_DIR, dataset_name, 'Classification_Results_KDE_RF.csv')

    targets, ew_values = load_data(data_file)
    print(f"Loaded {len(targets)} spectra from '{dataset_name}' with {ew_values.shape[1]} spectral lines.")

    kderf_model = load_kde_rf_model()
    predictions = kderf_model.predict(ew_values)
    probabilities = kderf_model.predict_proba(ew_values)

    df = save_results(output_csv_path, targets, predictions, probabilities)
    print(f"\nSaved KDE-RF classification results to: {output_csv_path}\n")
    print(df[['ID', 'KDE_RF_ST', 'Probability', 'Confidence Level']].to_string(index=False))


if __name__ == '__main__':
    main()
