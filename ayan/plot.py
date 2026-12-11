import numpy as np
import matplotlib.pyplot as plt

path = r"C:\Users\yoboy\Desktop\SYN SPECTRA\bstar_fort.7.txt"
wave, flux = np.loadtxt(path, usecols=(0, 1), unpack=True)
print(len(wave), wave.min(), wave.max())

plt.plot(wave, flux, lw=0.7)
plt.xlabel("Wavelength (Å)")
plt.ylabel("Flux (physical units)")
plt.show()