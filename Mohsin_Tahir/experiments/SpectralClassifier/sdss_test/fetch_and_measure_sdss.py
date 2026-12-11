import os
import sys
import struct
import subprocess
import numpy as np
import pandas as pd

# Paths
SDSS_TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_PATH = os.path.dirname(SDSS_TEST_DIR)
DATA_DIR = os.path.join(REPO_PATH, 'data')
SCRIPTS_DIR = os.path.join(REPO_PATH, 'scripts')
SPECTRA_DIR = os.path.join(SDSS_TEST_DIR, 'spectra')

INPUT_CATALOG = os.path.join(DATA_DIR, 'Skyserver_SQL11_23_2026 7_50_48 PM.csv')
OUTPUT_EW_CSV = os.path.join(DATA_DIR, 'sdss_20_stars.csv')
BENCHMARK_CSV = os.path.join(SDSS_TEST_DIR, 'sdss_20_stars_benchmark.csv')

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


def parse_sdss_spec_fits(fits_bytes):
    """Pure-Python parser for SDSS DR17 spec-lite FITS HDU 1 (COADD table)."""
    # Find HDU 1 (XTENSION = 'BINTABLE')
    xt = fits_bytes.find(b"XTENSION= 'BINTABLE'")
    if xt == -1:
        raise ValueError("BINTABLE HDU not found in FITS file")

    # Read header cards in 2880-byte blocks until END
    pos = xt
    header = {}
    while True:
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

    naxis1 = int(header['NAXIS1'])
    naxis2 = int(header['NAXIS2'])
    tfields = int(header['TFIELDS'])

    # Map FITS TFORM to struct format & byte size
    fmt_map = {'E': ('f', 4), 'D': ('d', 8), 'J': ('i', 4), 'I': ('h', 2), 'K': ('q', 8), 'B': ('B', 1)}
    col_names = []
    struct_fmt = '>'
    for idx in range(1, tfields + 1):
        name = header.get(f'TTYPE{idx}', f'col{idx}').lower()
        tform = header[f'TFORM{idx}'].strip()
        code = tform[-1]
        count = int(tform[:-1]) if len(tform) > 1 else 1
        col_names.append(name)
        struct_fmt += f'{count}{fmt_map[code][0]}'

    if struct.calcsize(struct_fmt) != naxis1:
        raise ValueError(f"Row size mismatch: {struct.calcsize(struct_fmt)} != {naxis1}")

    flux_i = col_names.index('flux')
    loglam_i = col_names.index('loglam')
    ivar_i = col_names.index('ivar')

    raw_table = fits_bytes[pos:pos + naxis1 * naxis2]
    rows = list(struct.iter_unpack(struct_fmt, raw_table))
    flux = np.array([r[flux_i] for r in rows], dtype=np.float64)
    loglam = np.array([r[loglam_i] for r in rows], dtype=np.float64)
    ivar = np.array([r[ivar_i] for r in rows], dtype=np.float64)
    wave_vac = 10.0 ** loglam
    return pd.DataFrame({'Wavelength': wave_vac, 'Flux': flux, 'IVar': ivar})


def download_sdss_spectrum_csv(plate, mjd, fiberid):
    """Download SDSS DR17 spec-lite FITS from SAS archive and cache parsed CSV in sdss_test/spectra/."""
    os.makedirs(SPECTRA_DIR, exist_ok=True)
    cache_path = os.path.join(SPECTRA_DIR, f"spec-{plate:04d}-{mjd}-{fiberid:04d}.csv")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 1000:
        return cache_path

    # Official SDSS DR17 SAS archive URLs (BOSS/eBOSS v5_13_2 and legacy SDSS 26 / 103 / 104)
    candidate_urls = [
        f"https://data.sdss.org/sas/dr17/eboss/spectro/redux/v5_13_2/spectra/lite/{plate:04d}/spec-{plate:04d}-{mjd}-{fiberid:04d}.fits",
        f"https://data.sdss.org/sas/dr17/sdss/spectro/redux/26/spectra/lite/{plate:04d}/spec-{plate:04d}-{mjd}-{fiberid:04d}.fits",
        f"https://data.sdss.org/sas/dr17/sdss/spectro/redux/103/spectra/lite/{plate:04d}/spec-{plate:04d}-{mjd}-{fiberid:04d}.fits",
        f"https://data.sdss.org/sas/dr17/sdss/spectro/redux/104/spectra/lite/{plate:04d}/spec-{plate:04d}-{mjd}-{fiberid:04d}.fits",
    ]
    if plate < 3500:
        candidate_urls = candidate_urls[1:] + candidate_urls[:1]

    import requests
    headers = {'User-Agent': 'Mozilla/5.0 (SDSS-SpectralClassifier-Research)'}
    last_err = None
    for url in candidate_urls:
        try:
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 200 and resp.content.startswith(b'SIMPLE'):
                df = parse_sdss_spec_fits(resp.content)
                df.to_csv(cache_path, index=False)
                return cache_path
            last_err = f"HTTP {resp.status_code} for {url}"
        except Exception as e:
            last_err = str(e)

    raise RuntimeError(f"Could not download spec-{plate:04d}-{mjd}-{fiberid:04d}: {last_err}")


def measure_ew(wave_rest, flux, ivar, line_win, left_cont, right_cont, sentinel):
    """Measure negative absorption Equivalent Width (A) and uncertainty."""
    l_mask = (wave_rest >= left_cont[0]) & (wave_rest <= left_cont[1]) & (ivar > 0)
    r_mask = (wave_rest >= right_cont[0]) & (wave_rest <= right_cont[1]) & (ivar > 0)
    w_mask = (wave_rest >= line_win[0]) & (wave_rest <= line_win[1]) & (ivar > 0)

    if l_mask.sum() < 2 or r_mask.sum() < 2 or w_mask.sum() < 3:
        return sentinel, sentinel

    # Robust continuum anchors (median flux on left and right sidebands)
    w_left = np.median(wave_rest[l_mask])
    f_left = np.median(flux[l_mask])
    w_right = np.median(wave_rest[r_mask])
    f_right = np.median(flux[r_mask])

    if f_left <= 0 or f_right <= 0 or w_right == w_left:
        return sentinel, sentinel

    w = wave_rest[w_mask]
    f = flux[w_mask]
    iv = ivar[w_mask]

    # Linear continuum across the line window
    slope = (f_right - f_left) / (w_right - w_left)
    f_cont = f_left + slope * (w - w_left)
    if np.any(f_cont <= 0):
        return sentinel, sentinel

    # Absorption EW (negative convention: EW = -integral(1 - F/Fc) dlambda)
    norm_flux = f / f_cont
    integrand = norm_flux - 1.0  # negative when flux < continuum (absorption)
    ew = float(np.trapezoid(integrand, w))

    # Propagate flux uncertainty into EW error
    dw = np.gradient(w)
    sigma_f = 1.0 / np.sqrt(iv)
    ew_err = float(np.sqrt(np.sum((dw * sigma_f / f_cont) ** 2)))

    # If line is not detected in absorption (emission or noise < 1.5 sigma), use paper's sentinel
    if ew >= 0.0 or abs(ew) < 1.5 * ew_err:
        return sentinel, sentinel

    return ew, ew_err


def main():
    download_only = '--download-only' in sys.argv
    measure_only = '--measure-only' in sys.argv

    catalog = pd.read_csv(INPUT_CATALOG, comment='#')
    print(f"Loaded SDSS catalog with {len(catalog)} stars from: {INPUT_CATALOG}\n")

    if download_only:
        ok = 0
        for idx, row in catalog.iterrows():
            plate, mjd, fiberid = int(row['plate']), int(row['mjd']), int(row['fiberid'])
            print(f"[{idx+1:2d}/{len(catalog)}] Downloading spec-{plate:04d}-{mjd}-{fiberid:04d}...", end=' ', flush=True)
            try:
                download_sdss_spectrum_csv(plate, mjd, fiberid)
                print("OK")
                ok += 1
            except Exception as e:
                print(f"FAILED ({e})")
        print(f"\nDownloaded {ok}/{len(catalog)} spectra into {SPECTRA_DIR}")
        return

    ew_rows = []
    meta_rows = []

    for idx, row in catalog.iterrows():
        plate = int(row['plate'])
        mjd = int(row['mjd'])
        fiberid = int(row['fiberid'])
        subclass = str(row['subclass']).strip()
        sn = float(row['snMedian'])
        z = float(row['z'])
        star_id = f"sdss_{idx:02d}_{plate}_{mjd}_{fiberid}"

        print(f"[{idx+1:2d}/{len(catalog)}] Processing {star_id} (SDSS: {subclass}, S/N={sn:.1f})...", end=' ', flush=True)
        try:
            cache_path = os.path.join(SPECTRA_DIR, f"spec-{plate:04d}-{mjd}-{fiberid:04d}.csv")
            spec_csv = cache_path if measure_only else download_sdss_spectrum_csv(plate, mjd, fiberid)
            spec = pd.read_csv(spec_csv)
            wave_vac = spec['Wavelength'].to_numpy(dtype=np.float64)
            flux = spec['Flux'].to_numpy(dtype=np.float64)
            ivar = spec['IVar'].to_numpy(dtype=np.float64)

            wave_air = vac_to_air(wave_vac)
            wave_rest = wave_air / (1.0 + z)

            detected = 0
            for line_name, line_win, left_cont, right_cont, sentinel in LINE_SPECS:
                ew, ew_err = measure_ew(wave_rest, flux, ivar, line_win, left_cont, right_cont, sentinel)
                if ew < 0:
                    detected += 1
                ew_rows.append((star_id, line_name, ew, ew_err))

            meta_rows.append({
                'ID': star_id,
                'plate': plate,
                'mjd': mjd,
                'fiberid': fiberid,
                'SDSS_subclass': subclass,
                'snMedian': round(sn, 2),
                'lines_detected': detected,
            })
            print(f"OK ({detected}/17 lines detected)")
        except Exception as e:
            print(f"FAILED ({e})")

    if not ew_rows:
        print("\nNo spectra were successfully downloaded. Exiting.")
        sys.exit(1)

    # Save measured EWs in exact test_sample format
    with open(OUTPUT_EW_CSV, 'w', encoding='utf-8') as f:
        f.write('#spec,line,ew,ew_err\n')
        for star_id, line_name, ew, ew_err in ew_rows:
            f.write(f"{star_id},{line_name},{ew:.6f},{ew_err:.6f}\n")
    print(f"\nSaved measured EWs for {len(meta_rows)} stars to: {OUTPUT_EW_CSV}")

    # Run all 3 classifier scripts on data/sdss_20_stars.csv
    for script_name in ['run_rf.py', 'run_kde_rf.py', 'run_prf.py']:
        script_path = os.path.join(SCRIPTS_DIR, script_name)
        print(f"\n--- Running {script_name} ---")
        subprocess.run([sys.executable, script_path, OUTPUT_EW_CSV], check=True)

    # Combine predictions with SDSS ground-truth labels
    res_dir = os.path.join(REPO_PATH, 'results', 'sdss_20_stars')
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

    print(f"\n=== BENCHMARK COMPARISON (saved to {BENCHMARK_CSV}) ===\n")
    cols = [
        'ID', 'SDSS_subclass', 'lines_detected',
        'RF_ST', 'RF_Prob', 'RF_Total_O_Prob', 'RF_Total_B_Prob',
        'KDE_RF_ST', 'KDE_RF_Prob', 'PRF_ST', 'PRF_Prob',
    ]
    print(bench[cols].to_string(index=False))


if __name__ == '__main__':
    main()
