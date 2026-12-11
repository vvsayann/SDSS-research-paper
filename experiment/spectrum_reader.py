"""Read the five-row LAMOST low-resolution primary-array FITS format."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from astropy.constants import c
from astropy.io import fits


C_KMS = c.to_value("km/s")


@dataclass(frozen=True)
class LamostSpectrum:
    path: Path
    header: fits.Header
    flux: np.ndarray
    inverse_variance: np.ndarray
    wavelength: np.ndarray
    and_mask: np.ndarray
    or_mask: np.ndarray

    @property
    def good_pixels(self):
        """Use the same conservative OR-mask policy as the saved SLAM model."""
        ivar = self.inverse_variance
        return np.isfinite(self.flux) & np.isfinite(ivar) & (ivar > 0) & (self.or_mask == 0)

    def rest_wavelength(self, *, radial_velocity_kms=None):
        """Return rest vacuum angstroms using pipeline Z or a heliocentric stellar RV."""
        if self.header.get("VACUUM") is not True or self.header.get("HELIO") is not True:
            raise ValueError(f"{self.path}: expected heliocentric vacuum wavelengths")
        if radial_velocity_kms is None:
            try:
                redshift = float(self.header["Z"])
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"{self.path}: missing or invalid FITS redshift Z") from error
            if not np.isfinite(redshift) or redshift <= -1:
                raise ValueError(f"{self.path}: missing or invalid FITS redshift Z")
            doppler_factor = 1 + redshift
        else:
            beta = radial_velocity_kms / C_KMS
            if not np.isfinite(beta) or abs(beta) >= 1:
                raise ValueError(f"{self.path}: invalid heliocentric radial velocity")
            doppler_factor = np.sqrt((1 + beta) / (1 - beta))
        return self.wavelength / doppler_factor


class SpectrumReader:
    """Read flux, inverse variance, wavelength, masks, and observation metadata."""

    @staticmethod
    def read(path):
        path = Path(path)
        with fits.open(path) as hdul:
            primary = hdul[0]
            data = primary.data
            if data is None or data.ndim != 2 or data.shape[0] != 5 or data.shape[1] < 2:
                raise ValueError(f"{path}: expected a five-row LAMOST FITS primary HDU")
            flux, ivar, wave, and_mask, or_mask = data.astype(float)
            header = primary.header.copy()
        if not np.isfinite(wave).all() or wave[0] <= 0 or not np.all(np.diff(wave) > 0):
            raise ValueError(f"{path}: wavelengths must be positive, finite and increasing")
        return LamostSpectrum(path, header, flux, ivar, wave, and_mask, or_mask)
