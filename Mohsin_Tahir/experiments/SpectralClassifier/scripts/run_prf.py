import math
import os
import sys
import types
import warnings
from collections import defaultdict
import numpy as np
import pandas as pd
import joblib

warnings.filterwarnings('ignore')

# Paths
REPO_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(REPO_PATH, 'models')
DEFAULT_DATA_FILE = os.path.join(REPO_PATH, 'data', 'test_sample')
RESULTS_DIR = os.path.join(REPO_PATH, 'results')

FINAL_MODEL_PATH = os.path.join(MODEL_DIR, 'PRF_best_model_17_lines_FINAL.joblib')

SELECTED_LINES = [
    'HeI/4009', 'HeI/4026', 'SiIV/4088', 'SiIV/4116', 'HeI/4121', 'SiII/4130',
    'HeI/4144', 'HeII/4200', 'FeII/4233', 'HeI/4387', 'OII/4416', 'HeI/4471',
    'MgII/4481', 'HeII/4541', 'SiIII/4553', 'OII+CIII/4645', 'HeII/4686'
]

CLASS_NAMES = ['B0', 'B1', 'B2', 'B3-B4', 'B5-B7', 'B8', 'B9', 'O2-O6', 'O7', 'O8', 'O9']
SQRT2 = math.sqrt(2.0)


# --- Compatibility shim for unpickling PRF_best_model_17_lines_FINAL.joblib ---
class _tree:
    def predict_node(self, x, dx, keep_proba=0.05, p_curr=1.0):
        if self.results is not None:
            return p_curr * self.results

        feat = self.feature_index
        thresh = self.feature_threshold
        val = x[feat]
        err = dx[feat] if dx is not None else 0.0

        if math.isnan(val):
            p_true = self.p_right
        elif err <= 0.0 or val > 0.0:
            # Positive EW values are missing-line sentinel flags (0.1..1.9); always split deterministically
            p_true = 1.0 if val > thresh else 0.0
        else:
            p_true = 0.5 * (1.0 - math.erf((thresh - val) / (err * SQRT2)))

        p_false = 1.0 - p_true
        res = np.zeros(11, dtype=np.float64)
        if p_true * p_curr > keep_proba:
            res += self.true_branch.predict_node(x, dx, keep_proba, p_curr * p_true)
        if p_false * p_curr > keep_proba:
            res += self.false_branch.predict_node(x, dx, keep_proba, p_curr * p_false)
        return res


class DecisionTreeClassifier:
    def predict_proba_one(self, x, dx, keep_proba=0.05):
        return self.tree_.predict_node(x, dx, keep_proba=keep_proba, p_curr=1.0)


class RandomForestClassifier:
    def predict_proba(self, X, dX=None):
        X = np.asarray(X, dtype=np.float64)
        dX = np.asarray(dX, dtype=np.float64) if dX is not None else np.zeros_like(X)
        kp = getattr(self, 'keep_proba', 0.05)

        all_probs = []
        for i in range(len(X)):
            tree_preds = [
                est.tree_.predict_node(X[i], dX[i], keep_proba=kp, p_curr=1.0)
                for est in self.estimators_
            ]
            p_mean = np.mean(tree_preds, axis=0)
            p_sum = p_mean.sum()
            if p_sum > 0:
                p_mean = p_mean / p_sum
            all_probs.append(p_mean)
        return np.asarray(all_probs, dtype=np.float64)

    def predict(self, X, dX=None, return_probs=False):
        probs = self.predict_proba(X, dX=dX)
        idx = np.argmax(probs, axis=1)
        if hasattr(self, 'label_dict') and isinstance(self.label_dict, dict):
            preds = np.asarray([str(self.label_dict[i]) for i in idx])
        else:
            preds = np.asarray([CLASS_NAMES[i] for i in idx])
        if return_probs:
            return preds, probs
        return preds


def register_prf_shim():
    m_prf = types.ModuleType('PRF')
    m_prf_prf = types.ModuleType('PRF.PRF')
    m_prf_tree = types.ModuleType('PRF.tree')

    m_prf_prf.RandomForestClassifier = RandomForestClassifier
    m_prf_prf.DecisionTreeClassifier = DecisionTreeClassifier
    m_prf_tree._tree = _tree

    m_prf.PRF = m_prf_prf
    m_prf.tree = m_prf_tree
    m_prf.prf = RandomForestClassifier

    sys.modules['PRF'] = m_prf
    sys.modules['PRF.PRF'] = m_prf_prf
    sys.modules['PRF.tree'] = m_prf_tree


def load_prf_model():
    register_prf_shim()
    print(f"Loading PRF model with built-in PRF shim: {FINAL_MODEL_PATH}")
    return joblib.load(FINAL_MODEL_PATH)


def load_data(filepath):
    unseen_data = defaultdict(dict)
    unseen_err = defaultdict(dict)
    with open(filepath, 'r') as inf:
        for line in inf:
            if not line.startswith('#'):
                col = line.strip().split(',')
                target_name = col[0]
                spec_line = col[1]
                unseen_data[target_name][spec_line] = float(col[2])
                unseen_err[target_name][spec_line] = float(col[3])

    targets = np.asarray(list(unseen_data.keys()))
    ew_values = np.asarray(
        [[unseen_data[t][line] for line in SELECTED_LINES] for t in targets],
        dtype=np.float64
    )
    ew_errors = np.asarray(
        [[unseen_err[t][line] for line in SELECTED_LINES] for t in targets],
        dtype=np.float64
    )
    return targets, ew_values, ew_errors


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
            'PRF_ST': str(pred_st),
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
    output_csv_path = os.path.join(RESULTS_DIR, dataset_name, 'Classification_Results_PRF.csv')

    targets, ew_values, ew_errors = load_data(data_file)
    print(f"Loaded {len(targets)} spectra from '{dataset_name}' with {ew_values.shape[1]} spectral lines and uncertainties.")

    prf_model = load_prf_model()
    predictions, probabilities = prf_model.predict(X=ew_values, dX=ew_errors, return_probs=True)

    df = save_results(output_csv_path, targets, predictions, probabilities)
    print(f"\nSaved PRF classification results to: {output_csv_path}\n")
    print(df[['ID', 'PRF_ST', 'Probability', 'Confidence Level']].to_string(index=False))


if __name__ == '__main__':
    main()
