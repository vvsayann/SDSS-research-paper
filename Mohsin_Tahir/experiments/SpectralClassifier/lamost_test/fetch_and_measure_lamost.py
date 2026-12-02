import glob
import gzip
import os
import struct
import subprocess
import sys
import numpy as np
import pandas as pd

# Paths
LAMOST_TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_PATH = os.path.dirname(LAMOST_TEST_DIR)
DATA_DIR = os.path.join(REPO_PATH, 'data')
SCRIPTS_DIR = os.path.join(REPO_PATH, 'scripts')
SPECTRA_DIR = os.path.join(LAMOST_TEST_DIR, 'spectra')

OUTPUT_EW_CSV = os.path.join(DATA_DIR, 'lamost_stars.csv')
BENCHMARK_CSV = os.path.join(LAMOST_TEST_DIR, 'lamost_benchmark.csv')

# 17 spectral lines: (name, line_window (air A), left_cont, right_cont, missing_sentinel)
LINE_SPECS = [
    ('HeI/4009',      (4003.5, 4015.0), (3992.0, 4002.0), (4015.5, 4019.5), 0.1),
    ('HeI/4026',      (4019.0, 4034.0), (4015.0, 4019.0), (4035.0, 4048.0), 0.2),
    ('SiIV/4088',     (4085.0, 4092.5), (4075.0, 4083.0), (4092.8, 4095.5), 0.3),
    ('SiIV/4116',     (4112.5, 4118.5), (4109.0, 4112.2), (4124.5, 4127.0), 0.6),
    ('HeI/4121',      (4118.2, 4124.2), (4111.0, 4113.5), (4124.5, 4127.0), 0.7),
    ('SiII/4130',     (4125.5, 4134.5), (4123.0, 4125.5), (4135.0, 4139.0), 0.8),
    ('HeI/4144',      (4137.5, 4150.5), (4134.0, 4137.5), (4151.0, 4160.0), 0.9),
    ('HeII/4200',     (4194.0, 4206.0), (4184.0, 4193.0), (4207.0, 4218.0), 1.0),
    ('FeII/4233',     (4228.5, 4238.0), (4219.0, 4227.5), (4239.0, 4249.0), 1.1),
    ('HeI/4387',      (4380.0, 4395.5), (4369.0, 4379.0), (4396.5, 4408.0), 1.2),
    ('OII/4416',      (4411.0, 4421.0), (4402.0, 4410.0), (4422.0, 4432.0), 1.3),
    ('HeI/4471',      (4463.5, 4477.0), (4452.0, 4462.0), (4487.0, 4498.0), 1.4),
    ('MgII/4481',     (4477.2, 4485.5), (4452.0, 4462.0), (4487.0, 4498.0), 1.5),
    ('HeII/4541',     (4535.5, 4547.5), (4522.0, 4534.0), (4559.0, 4568.0), 1.6),
    ('SiIII/4553',    (4548.5, 4557.5), (4522.0, 4534.0), (4559.0, 4568.0), 1.7),
    ('OII+CIII/4645', (4634.0, 4656.0), (4620.0, 4633.0), (4658.0, 4672.0), 1.8),
    ('HeII/4686',     (4678.5, 4693.0), (4665.0, 4677.0), (4695.0, 4708.0), 1.9),
]


def vac_to_air(wave_vac):
    """Convert vacuum wavelengths (Angstroms) to standard air wavelengths (Morton 1991)."""
    s2 = (1.0e4 / wave_vac) ** 2
    n = 1.0 + 0.0000834254 + 0.02406147 / (130.0 - s2) + 0.00015998 / (38.9 - s2)
    return wave_vac / n


def _read_fits_header(fits_bytes, start_pos):
    header = {}
    pos = start_pos
    while pos < len(fits_bytes):
        block = fits_bytes[pos:pos + 2880]
        found_end = False
        for i in range(0, 2880, 80):
            card = block[i:i + 80].decode('ascii', errors='ignore')
            if card.startswith('END     '):
                found_end = True
                break
            if '=' in card:
                k, v = card.split('=', 1)
                k = k.strip()
                v = v.split('/')[0].strip().strip("'").strip()
                header[k] = v
        pos += 2880
        if found_end:
            break
    return header, pos


def parse_lamost_fits(filepath):
    """Pure-Python parser for LAMOST LRS .fits / .fits.gz files (supports both DR10 BINTABLE and legacy Image HDU)."""
    with open(filepath, 'rb') as f:
        raw = f.read()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)

    # Check if Extension 1 is a BINTABLE (LAMOST DR8/DR9/DR10 standard format)
    xt = raw.find(b"XTENSION= 'BINTABLE'")
    if xt != -1:
        header, data_pos = _read_fits_header(raw, xt)
        naxis1 = int(header['NAXIS1'])
        naxis2 = int(header['NAXIS2'])
        tfields = int(header['TFIELDS'])

        fmt_map = {'E': ('>f4', 4), 'D': ('>f8', 8), 'J': ('>i4', 4), 'I': ('>i2', 2), 'K': ('>i8', 8), 'B': ('u1', 1)}
        dtype_fields = []
        for idx in range(1, tfields + 1):
            name = header.get(f'TTYPE{idx}', f'col{idx}').lower()
            tform = header[f'TFORM{idx}'].strip()
            code = tform[-1]
            count = int(tform[:-1]) if len(tform) > 1 else 1
            np_fmt = fmt_map[code][0]
            if count > 1:
                dtype_fields.append((name, np_fmt, (count,)))
            else:
                dtype_fields.append((name, np_fmt))

        dt = np.dtype(dtype_fields)
        table = np.frombuffer(raw[data_pos:data_pos + naxis1 * naxis2], dtype=dt)
        names = [n.lower() for n in table.dtype.names]

        wave = np.asarray(table['wavelength'], dtype=np.float64).ravel()
        flux = np.asarray(table['flux'], dtype=np.float64).ravel()
        ivar = np.asarray(table['ivar'], dtype=np.float64).ravel() if 'ivar' in names else np.ones_like(flux)
        return wave, flux, ivar

    # Fallback: legacy LAMOST Primary 2D Image HDU (5 rows: flux, ivar, wavelength, andmask, ormask)
    header, data_pos = _read_fits_header(raw, 0)
    naxis1 = int(header['NAXIS1'])
    naxis2 = int(header['NAXIS2'])
    bitpix = int(header['BITPIX'])
    np_dt = '>f4' if bitpix == -32 else '>f8'
    arr = np.frombuffer(raw[data_pos:data_pos + naxis1 * naxis2 * abs(bitpix) // 8], dtype=np_dt).reshape((naxis2, naxis1))
    flux = arr[0].astype(np.float64)
    ivar = arr[1].astype(np.float64)
    wave = arr[2].astype(np.float64)
    return wave, flux, ivar


def download_lamost_spectrum(obsid, token=None, dr='dr10/v2.0'):
    """Download a LAMOST LRS spectrum (.fits.gz) by obsid and cache it in lamost_test/spectra/."""
    os.makedirs(SPECTRA_DIR, exist_ok=True)
    cache_path = os.path.join(SPECTRA_DIR, f"lamost_{obsid}.fits.gz")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 1000:
        return cache_path

    # Also check if user manually placed a spec-*.fits.gz containing this obsid
    import requests
    url = f"https://www.lamost.org/{dr}/spectrum/fits/{obsid}"
    params = {'token': token} if token else {}
    headers = {'User-Agent': 'Mozilla/5.0 (LAMOST-SpectralClassifier-Research)'}

    resp = requests.get(url, params=params, headers=headers, timeout=45, allow_redirects=True)
    resp.raise_for_status()

    # Verify it's actually a FITS or gzipped FITS file (not an HTML login page)
    if not (resp.content[:2] == b'\x1f\x8b' or resp.content.startswith(b'SIMPLE')):
        raise RuntimeError(
            f"Server returned HTML instead of FITS (login/token may be required). "
            f"Log in to lamost.org, copy your API token, and re-run with --token YOUR_TOKEN"
        )

    with open(cache_path, 'wb') as f:
        f.write(resp.content)
    return cache_path


def measure_ew(wave_rest, flux, ivar, line_win, left_cont, right_cont, sentinel):
    """Measure negative absorption Equivalent Width (A) and uncertainty."""
    l_mask = (wave_rest >= left_cont[0]) & (wave_rest <= left_cont[1]) & (ivar > 0)
    r_mask = (wave_rest >= right_cont[0]) & (wave_rest <= right_cont[1]) & (ivar > 0)
    w_mask = (wave_rest >= line_win[0]) & (wave_rest <= line_win[1]) & (ivar > 0)

    if l_mask.sum() < 2 or r_mask.sum() < 2 or w_mask.sum() < 3:
        return sentinel, sentinel

    w_left, f_left = np.median(wave_rest[l_mask]), np.median(flux[l_mask])
    w_right, f_right = np.median(wave_rest[r_mask]), np.median(flux[r_mask])
    if f_left <= 0 or f_right <= 0 or w_right == w_left:
        return sentinel, sentinel

    w = wave_rest[w_mask]
    f = flux[w_mask]
    iv = ivar[w_mask]

    slope = (f_right - f_left) / (w_right - w_left)
    f_cont = f_left + slope * (w - w_left)
    if np.any(f_cont <= 0):
        return sentinel, sentinel

    integrand = (f / f_cont) - 1.0  # negative for absorption
    ew = float(np.trapezoid(integrand, w))

    dw = np.gradient(w)
    sigma_f = 1.0 / np.sqrt(iv)
    ew_err = float(np.sqrt(np.sum((dw * sigma_f / f_cont) ** 2)))

    if ew >= 0.0 or abs(ew) < 1.5 * ew_err:
        return sentinel, sentinel

    return ew, ew_err


def find_catalog_csv():
    """Find the first LAMOST catalog CSV inside lamost_test/ (excluding benchmark CSV)."""
    candidates = [
        p for p in glob.glob(os.path.join(LAMOST_TEST_DIR, '*.csv'))
        if os.path.basename(p) != os.path.basename(BENCHMARK_CSV)
    ]
    return candidates[0] if candidates else None


def main():
    args = sys.argv[1:]
    token = None
    max_stars = 30
    catalog_path = None
    dr = 'dr10/v2.0'
    download_only = False
    measure_only = False

    i = 0
    while i < len(args):
        if args[i] == '--token' and i + 1 < len(args):
            token = args[i + 1]
            i += 2
        elif args[i] == '--limit' and i + 1 < len(args):
            max_stars = int(args[i + 1])
            i += 2
        elif args[i] == '--dr' and i + 1 < len(args):
            dr = args[i + 1]
            i += 2
        elif args[i] == '--download-only':
            download_only = True
            i += 1
        elif args[i] == '--measure-only':
            measure_only = True
            i += 1
        elif not args[i].startswith('--'):
            catalog_path = args[i]
            i += 1
        else:
            i += 1

    if catalog_path is None:
        catalog_path = find_catalog_csv()
    if not catalog_path or not os.path.exists(catalog_path):
        print("Usage: python lamost_test\\fetch_and_measure_lamost.py <lamost_catalog.csv> [--limit 30] [--token YOUR_TOKEN]")
        print(f"Or drop your exported LAMOST CSV file into: {LAMOST_TEST_DIR}")
        sys.exit(1)

    catalog = pd.read_csv(catalog_path, comment='#')
    # Normalize column names to lowercase
    catalog.columns = [c.strip().lower() for c in catalog.columns]
    if 'obsid' not in catalog.columns:
        print(f"Error: 'obsid' column not found in {catalog_path}. Columns found: {list(catalog.columns)}")
        sys.exit(1)

    catalog = catalog.head(max_stars)
    print(f"Loaded LAMOST catalog ({len(catalog)} stars) from: {catalog_path}\n")

    if download_only:
        ok = 0
        for idx, row in catalog.iterrows():
            obsid = int(row['obsid'])
            print(f"[{idx+1:2d}/{len(catalog)}] Downloading lamost_{obsid}...", end=' ', flush=True)
            try:
                download_lamost_spectrum(obsid, token=token, dr=dr)
                print("OK")
                ok += 1
            except Exception as e:
                print(f"FAILED ({e})")
                if 'HTML instead of FITS' in str(e):
                    break
        print(f"\nDownloaded {ok}/{len(catalog)} spectra into {SPECTRA_DIR}")
        return

    ew_rows = []
    meta_rows = []

    for idx, row in catalog.iterrows():
        obsid = int(row['obsid'])
        subclass = str(row.get('subclass', 'UNKNOWN')).strip()
        snrg = float(row.get('snrg', 0.0))
        z = float(row.get('z', 0.0))
        if np.isnan(z) or abs(z) > 0.1:
            z = 0.0
        star_id = f"lamost_{obsid}"

        print(f"[{idx+1:2d}/{len(catalog)}] {star_id} (LAMOST: {subclass}, snrg={snrg:.1f})...", end=' ', flush=True)
        try:
            cache_path = os.path.join(SPECTRA_DIR, f"lamost_{obsid}.fits.gz")
            fits_path = cache_path if measure_only else download_lamost_spectrum(obsid, token=token, dr=dr)
            wave_vac, flux, ivar = parse_lamost_fits(fits_path)
            wave_rest = vac_to_air(wave_vac) / (1.0 + z)

            detected = 0
            for line_name, line_win, left_cont, right_cont, sentinel in LINE_SPECS:
                ew, ew_err = measure_ew(wave_rest, flux, ivar, line_win, left_cont, right_cont, sentinel)
                if ew < 0:
                    detected += 1
                ew_rows.append((star_id, line_name, ew, ew_err))

            meta_rows.append({
                'ID': star_id,
                'obsid': obsid,
                'LAMOST_subclass': subclass,
                'snrg': round(snrg, 2),
                'lines_detected': detected,
            })
            print(f"OK ({detected}/17 lines detected)")
        except Exception as e:
            print(f"FAILED ({e})")

    if not ew_rows:
        print("\nNo LAMOST spectra were processed. Exiting.")
        sys.exit(1)

    with open(OUTPUT_EW_CSV, 'w', encoding='utf-8') as f:
        f.write('#spec,line,ew,ew_err\n')
        for star_id, line_name, ew, ew_err in ew_rows:
            f.write(f"{star_id},{line_name},{ew:.6f},{ew_err:.6f}\n")
    print(f"\nSaved measured EWs for {len(meta_rows)} stars to: {OUTPUT_EW_CSV}")

    for script_name in ['run_rf.py', 'run_kde_rf.py', 'run_prf.py']:
        script_path = os.path.join(SCRIPTS_DIR, script_name)
        print(f"\n--- Running {script_name} ---")
        subprocess.run([sys.executable, script_path, OUTPUT_EW_CSV], check=True)

    res_dir = os.path.join(REPO_PATH, 'results', 'lamost_stars')
    df_meta = pd.DataFrame(meta_rows)
    df_rf = pd.read_csv(os.path.join(res_dir, 'Classification_Results_RF.csv'))[
        ['ID', 'RF_ST', 'Probability', 'Total_O_Prob', 'Total_B_Prob']
    ].rename(columns={'Probability': 'RF_Prob', 'Total_O_Prob': 'RF_Total_O_Prob', 'Total_B_Prob': 'RF_Total_B_Prob'})
    df_kde = pd.read_csv(os.path.join(res_dir, 'Classification_Results_KDE_RF.csv'))[
        ['ID', 'KDE_RF_ST', 'Probability', 'Total_O_Prob', 'Total_B_Prob']
    ].rename(columns={'Probability': 'KDE_RF_Prob', 'Total_O_Prob': 'KDE_RF_Total_O_Prob', 'Total_B_Prob': 'KDE_RF_Total_B_Prob'})
    df_prf = pd.read_csv(os.path.join(res_dir, 'Classification_Results_PRF.csv'))[
        ['ID', 'PRF_ST', 'Probability', 'Total_O_Prob', 'Total_B_Prob']
    ].rename(columns={'Probability': 'PRF_Prob', 'Total_O_Prob': 'PRF_Total_O_Prob', 'Total_B_Prob': 'PRF_Total_B_Prob'})

    bench = df_meta.merge(df_rf, on='ID').merge(df_kde, on='ID').merge(df_prf, on='ID')
    bench.to_csv(BENCHMARK_CSV, index=False)

    print(f"\n=== LAMOST BENCHMARK COMPARISON (saved to {BENCHMARK_CSV}) ===\n")
    cols = [
        'ID', 'LAMOST_subclass', 'lines_detected',
        'RF_ST', 'RF_Prob', 'RF_Total_O_Prob',
        'KDE_RF_ST', 'KDE_RF_Prob', 'KDE_RF_Total_O_Prob',
        'PRF_ST', 'PRF_Prob', 'PRF_Total_O_Prob',
    ]
    print(bench[cols].to_string(index=False))


if __name__ == '__main__':
    main()
