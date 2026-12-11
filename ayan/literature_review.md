# Literature Review Log
**Logging about the papers I read and writing down the findings and drawbacks of each and any theory work I read.
Mainly working on B type stars**






## What I did:

## 15-09-26    
**Read arXiv:1802.01724** (NIR classification)
https://arxiv.org/pdf/1802.01724
- Used NIR spectra to classify stars instead of opitcal spectra.
- Used only 92 Stars data from APOGEE and was only applied on 4 stars.
- for benchmarking 4 spectral lines (Br11, Br13, and two He II ) were used.
- used simple linear relations for line strength instead of machine learning.  

**Drawbacks**  
- Was only applied on 4 stars which proves that this method is unstable to used as a benchmark. 
- In NIR spectra, very few spectral lines are available that can be appropiate for this method.

---------
## 17-09-26 T22:00   
**Read Kyris et al (2022, A&A 657)**
https://www.aanda.org/articles/aa/full_html/2022/01/aa40224-20/aa40224-20.html
- Uses Machine learning to automate classification of OB stars. 
- Data obtained from GOSS, LAMOST.
- Only the spectra with S/N ratio > 50 were used rest were discarded.
- 4 RF models were used for accurate results.
- Only 70% accuracy was obtained due to physical limitations, the EW's were overlapping.
- This method proved better for O type  than early B type.  

**Drawbacks**
- The bottleneck is physical and cannot be resolved using machine learning or any method.
- The data obtained was taken from 4 different surveys i,e was heterogeneous.
- Requires high quality data (data with S/N > 50).
- Not applicable on all OB stars, isn't valid for early B type comparatively.
------------

## 19-09-26 T14:18    
**Read arXiv:2003.09469v1** (classification using NIR spectrum)
https://arxiv.org/pdf/2003.09469v1
- 316 B-Star data obtained from APOGEE H-Band and LAMOST optical spectra. 
- For benchmarking, He I , Si II/V, Mg II and Balmer lines were used.
- measured EW and FWHM of Br11, Br13
- Used comparison between spectral lines obtained from optical and NIR spectra. 
- NIR provides additional information to distinguish late B and early A type stars.  

**Drawbacks**
- B3-A0 type stars give satisfactory results while B0-B2 stars deviate from it. (same as in other NIR papers)
- Classification relies on brackett lines which aren't that visible in NIR as compared to optical.
- Br13 dispersion near 16105A also lead to confusion.
- calibration of optical spectra with time to compare with NIR lead to data errors.
------------
## 19-09-26 T16:10  
**Read arXiv:2609.18590** (OB stars, tree-based ML)
https://arxiv.org/pdf/2609.18590
- Hand-measured equivalent widths were not used, but full normalized optical spectra (12,199 flux values) were used.
- Data: 1,535 OB stars and 80 A supergiants from IACOB (S/N > 50) taken from SIMBAD.
Compared 6 tree-based models: DT, RF, Extra Trees, XGBoost, LightGBM and HistGradientBoosting.
- 3 experiments: O/B/A (LightGBM ~98%), 6 bins of the spectral type (RF ~89%), spectral type + luminosity class (XGBoost ~77%).
- Showed that the models are based on real diagnostic lines: SHAP – used for O stars (He II), early B (Si III/O II/C III).  

**Drawbacks**  
Simbad labels are noisy (particularly for B stars) so accuracy is only a measure of consistency with Simbad. Tested only on a single uniform dataset (high resolution IACOB data downsampled to R = 4000); not tested on other instruments or other noisier survey data.
-The Be-star problem is not mentioned, as Be/Oe stars, Of?p stars and binary stars were excluded.
- No error bars and just 6 coarse bins and one split.
The problem of accuracy is not with the algorithm, but is actually a problem with the MK scheme itself.
----------
19-09-26 T22:43  
**Read Zenodo 13683948** (SDSS star classification, Random Forest)
https://zenodo.org/records/13683948
- Provides the classification of the main spectral classes A, F, G, K and carbon (C) stars from SDSS DR17.
- Inputs: u, g, r, i, z band values + Teff, log g, redshift, pseudocolor, variance.
- Imbalanced data using one Random Forest (100 trees) and compared 3 methods of imbalanced data: Original data, undersampling and SMOTE oversampling.
- Applied to two test sets: fixed (real data only) and stratified (can include synthetic data).
Accuracy for the stratified set: 0.87 original, 0.86 undersampled, 0.94 oversampled.  

**Drawbacks**
- The 0.94 is inflated: Test set has synthetic SMOTE samples. This is remarkably low considering that the real-data fixed set has the value of ~0.59.
Too few number of "O" stars, "B" stars are not classified.
The “C” class consists of carbon stars, carbon white dwarfs and CVs, which is not a single class.
Broad-band (not line-level) spectral class information. Teff already has much of the spectral class information encoded.
- No algorithm, no feature-important analysis, no error bars.
- The benchmark comparison contains various tasks and datasets (e.g. a 0.97 result is a binary A vs F).

---------------

## 27-09-26 T17:30    
**Read arXiv:2407.04163** (NIR Classifcation of B type stars)
https://arxiv.org/pdf/2407.04163

The B star classification system had not been changed for a long time, older benchmarking criteria was not capable to distinguish
between subtypes having high S/N and the existing benchmarking standards had some inconsistencies as well, authors wanted to make a new
classification benchmarking / grid system, 

| Spectral Line     | Purpose                      |
|-------------------|------------------------------|
| Balmer line       | Luminosity / surface gravity | 
| Si/He I ratios    | Early B stars B0-B2          | 
| He I/Mg II ratios | Temperature classification   | 

They took HERMES high resolution spectra (R ~ 85000) which also had binary star system and Be stars as well which were later on removed to
solely focus on B star classification and developing a grid / benchmarking system for it, only 157 stars remainded for this and the resolution was
changed to ~ 4000, using the balmer line they introduced a luminosity criterion based on the balmer lines which was calibrated using 
α Persei (a star in the constellation Perseus), IC 4665 (Summer beehive cluster in constellation Ophiuchus) and Pleiades with 
Gaia distances, see [Gaia](./theory.md#gaia-distance-)  
and for the stars earlier than B2 Si /He I line were used because balmer lines are easily influenced due to gravity so with change in graivty
they will use their reliability as well, 

**Key-results:** The authors made a new list of 158 B type star, this new benchmark method matches the star's surface gravity
and true brightness which wasn't the case in the older methods. They also found that some very detailed types and separating some types
like B6 and B7 isn't very useful at this resolution. One very important thing in the paper was that the star's rotation also changes the 
He I / Mg II line ratio so older methods might work well for some stars.

**Drawbacks:** Some classes such as II, IV don't have good standard stars so they are harder to classify properly, This method also does not work
that accurately for stars earlier than B2 and for very bright supergiants because their stellar winds can affect the spectral lines.
This method is mainly designed for stars which have abuandace of metal lines similar to that of our sun which are at higher temperature so this might
not be reliable as temperature varies a lot. check [Stellar](./theory.md#Stellar-winds)  
Finally this method has to be done with careful / picked parameters such as the spectra picked, on top of that it has to be done manually by experts,
it is not a computer based automation yet so it takes a long amount of time and can have a far greater possible error %.



---------------------

## 28-09-26 T18:20  
**Read arXiv:2003.09469v1**  
https://arxiv.org/pdf/2003.09469  
Authors took 316 candidate B type stars manually selected in H Band from APOGEE (R ~ 22,500) and took optical spectra from LAMOST
(R~1800) to form a sample between optical and NIR spectra. Then they used MK (used when we need to find both the temperature and
the luminiosity of the star) style criteria [luminosity-criteria](./theory.md#luminosity-criteria), they used the following line ratios for benchmarking / template matching:

| Spectral Line             | Purpose                   |
|---------------------------|---------------------------|
| Si III/Si IV              | For early stars B0-B2/B3  | 
| He I/Mg II and He I/Si II | For mid types B3-B5       | 
| Balmer line and N II/He I | For luminosity indicators | 

Then they measured the EW and FWHM of Br11 and Br13 line using gaussian profile. They used these EW results and developed a linear
relationship with Br11+Br13 using jackknife resampling (You basically perform automation -> you run your classification but by 
each iteration you remove one thing till you run out.) which was restricted to B3-A0 stars for better results and accuracy.

**Key-results:** Br11 and Br13 increase linearly toward later spectral type (which is consistent with early O and early B type) however
Br13 gets scattered due to being blended as wavelength increases to ~16000 A. The fitted relation(which was earlier obtained with the help of
gaussian fitting)   
**SpType = 0.503 * EW[Br11 + Br13]** classifies B3-A0 stars within one spectral subtype.
FWHM of brackett lines work better at cooler stars compared to hot stars. See the [reason](./theory.md#fwhm)  
As the temperature increases, more metal lines appear but, they cannot be used as standard benchmark. 

**Drawbacks:** This calibration works well for only A0-B3 stars (the FWHM broadening being the main reason) along with this
method can be dominated by stars since luminosity is playing an important role in NIR and the seperation between the luminosity
and temperature isn't well established as well, As mentioned early Br13 was being blended but this issue was only flagged but not removed
at all, The spectrums were picked exclusively knowing the emission lines so it cannot be used as a generic methods for other random
spectras as well. 

----------------

## 03-10-26 T22:03  
**Read arXiv:2607.15409**  
https://arxiv.org/pdf/2607.15409  
B type stars have a very short amount of time in pre-main-sequence (PMS) before they get a stable core hydrogen burning. Authors found
some stars around the orion nebula that were previously classified with luminosity class I-III, but they combined spectral classification to re-classify
these stars again and improve the data-set of early stars around Orin.

| Feature                                      | Purpose                                                  |
|----------------------------------------------|----------------------------------------------------------|
| Gaia DR3, 2MASS / WISE                       | Select candidiates and construct optical / infrared CMDs | 
| Br11 + Br13 EW's                             | Estimate infrared spectral types from B2 to A0           | 
| Si/ He line ratios                           | Classifiy B stars optically                              |
| Balmer line profiles and optical metal lines | Check luminosity class and evolved star labels           | 
| PARSEC evolutionary tracks                   | Estime age, mass of the star                             |  

Authors matched sources in Gaia, 2MASS within 1arc second searching a specific region around the Orion Nebula. Along with that the brightness and color cuts reduced
~ 49000 sources to 53 B/early A type candidates, Out of these 53 37 had infrared spectral, 27 had optical spectra and 48 had at least one kind of the spectra. They took 
infrared data from APOGEE, while optical was obtained from LAMOST and ESO observations of archives. For infrared classification they developed a linear relationship 
between spectral type and combined the strength of Br11 and Br13, using three benchmarking templates per subtype from A0 to B2. Meanwhile, the optical line ratios and direct
comparisons also worked out, They also examined the balmer lines and metal lines [metal-lines](./theory.md#metal-lines)  , for early B stars without optical spectra they used 
NIR and surface gravity measures to provide luminosity constraints.  
**Key-results:** Authors obtained spectral classifications for 48 stars and age/mass for all 53 they narrowed down, optical and infrared
classifications generally narrowed down to one spectral subtype, several stars which were previously classified in the subtype I-III showved different class such as V-like spectra
according to this method. Some stars whoed variable brackett profiles, emission, magnetic pecularities making them useful for a following classification method similar to this one.    
**Drawbacks:** This method is very unreliable and incomplete because stars needed detections in all three catalogues and had to pass color cuts manually, compared to another 
catalogue 16 similar early type stars were missing in this sample while this sample included 23 absent form the comparison catalogue.
The brackett linear relation becames unreliable to stars later than A0 and emission can disrupt it. 


----------------------

## 04-10-26 T22:33  

**Read Hanson_1998**  
https://iopscience.iop.org/article/10.1086/300556/pdf  
Early studies showed that hydrogen and helium lines in the H band change with the spectral type, but had too few standards to separate temperature effects from luminosity effects.
The authors investigated these luminosity affects and developed a compact H-band classification scheme for late O and B stars.

| Spectral feature                 | Purpose                                                                             |
|----------------------------------|-------------------------------------------------------------------------------------|
| Br11 hydrogen line               | Spectral-type information, its width also helps distinguish dwarfs from supergiants |
| He II                            | Indicates O-type atmospheres                                                        |
| He I                             | Helps classify OB stars, but depends on both temperature and luminosity             |
| Br11/He I equivalent-width ratio | Helps distinguish early/mid-B dwarfs from supergiants of similar spectral type      |

Authors studies 34 spectroscopic standards spanning late O to late B, concentrating on dwarfs and supergiants. Spectra were obtained in 1997 with Fspec at the multiple mirror telescope
and Bok telescope at ~ 2000. S/N was > 120, although some spectra were at ~ 100. The classification features fit within the small interval 1.66 to 1.7 um.
Atmospheric absorption was removed using A-dwarf standards. They measured EW, and examined line profiles. They compared these measurements with established optical spectral types
and luminosity classes. Their approach consisted first that whether the star was a dwarf or supergiant, then do He and Br11 strength detection.  
**Key-results:** At the same B spectral type, supergiants generally showed stronger He I and weaker Br11 than dwarfs, while dwarfs showed broader Br11 profiles, read  [Br11](./theory.md#br11). Therefore, these line
strengths cannot be used for temperature indication without keeping the surface gravity and luminosity in consideration. He II was only detection in O type star in this example, around O9.
They followed these set of instructions for classification of dwarfs  

| Observed absorption pattern       | Suggested classification |
|-----------------------------------|--------------------------|
| Br11, He I and He II all detected | Late O or earlier        |
| Br11, He I , no detected He II    | O9–B1                    |
| Br11 , with He I                  | B2–B3                    |
| Br11  , without detected He I     | Late B to early A        |

These are broad guides and they weren't limited to this, but they followed these roughly. The authors suggested a precision of ~ two to three spectral subclasses when luminosity is known.
The Br11/He I ratio is generally larger in early/mid B dwarfs than in supergiants of the same type.
They also recommended S/N > 100 , R ~ 2000 or higher and comparison standards observed similar resolutions.  
**Drawbacks:** The 34 star sample is too small to make this as a reliable benchmarking guide that can be used for any sample. Temperature and luminosity are independent
Br11 measurements are affected by the removal of hydrogen absorption lines from atmospheric correct and by locating the continuum in the lines, the authors advised against trusting Br11
EW to better than 0.3A. The narrow wavelength interval includes only Br11 from hydrogen brackett series, testing additional brackett lines requires wider coverage and the possible He II 
luminosity effect needs a larger star sample.

-------------------


## 07-10-2026 T22:10  
**Read arXiv:1902.07607**  
https://arxiv.org/pdf/1902.07607  
OB stars are hot, bright stars that help us study stellar evolution and the structure of the Milky Way. Earlier catalogues mainly contained nearby or bright objects,
so many faint and distant OB stars were missing. The authors searched LAMOST DR5 for these stars, especially toward the outer Galactic disk, and tested whether
MKCLASS could assign their spectral subtypes and luminosity classes. Their main approach was to select likely hot stars from spectral lines and then inspect them manually.

| Spectral line / feature                  | Purpose                                                      |
|------------------------------------------|--------------------------------------------------------------|
| Ca II K compared with Hγ                 | Select likely hot stars using their absorption strengths      |
| Mean strength of nine Fe-line indices    | Remove cooler stars with stronger iron absorption             |
| Hydrogen and He I absorption             | Confirm likely B stars during visual inspection               |
| He II features                          | Recognize hotter O stars                                     |
| He I 4471 / Mg II 4481                   | Help distinguish later B subtypes from early A stars          |
| Silicon and other metal features         | Help assign subtype and luminosity class                     |
| MKCLASS reference spectra               | Compare each observed spectrum with established MK standards |

The authors used LAMOST low-resolution optical spectra, covering approximately 3700-9000 Å at R ~ 1800. Requiring g-band S/N > 15 left 4,940,840 stellar spectra.
This is the number of observations, not different stars, because some stars were observed more than once. They measured equivalent widths (EW), which describe the
strength of absorption lines, and first compared Ca II K with Hγ to select likely hot stars. They then used the average strength of nine iron features to reject cooler
stars, since these generally show stronger metal absorption. These cuts selected 122,504 candidate spectra. Another 2,055 spectra with incomplete measurements were
included, giving 124,559 candidates for visual inspection. The authors checked hydrogen and helium features to confirm normal OB stars and separate hot subdwarfs
and white dwarfs, which can otherwise resemble them.

The classification has two parts: subtype describes the temperature sequence, while luminosity class helps distinguish dwarfs, giants and supergiants.
A star can therefore be identified as B type without having a reliable detailed subtype or luminosity class. This explains why the catalogue can contain
visually confirmed OB stars even when MKCLASS fails. The line-selection stage only finds promising candidates; it does not establish their final classification.
Likewise, repeated spectra can help check an object but must not be counted as separate stars. Keeping candidates, confirmed objects and individual spectra
separate is necessary when interpreting the catalogue size and the reported recovery percentages.

For more detailed classification, MKCLASS compared the confirmed normal OB spectra with standard reference spectra. The reference library was adjusted from
1.8 Å to 2.8 Å resolution to match the measured width of LAMOST blue-region lines. This makes the comparison fairer because different instrumental resolutions
change how broad and blended the lines appear. The authors also manually checked 5,000 survey spectra within |Galactic latitude| < 20° to estimate how many
OB spectra their selection recovered. A separate comparison with 646 manually classified spectra tested the agreement of MKCLASS subtypes and luminosity classes.  
**Key-results:** The catalogue contains 22,901 spectra of 16,032 different objects, divided as follows:

| Object type     | Spectra | Different stars |
|-----------------|---------|-----------------|
| Normal O stars  | 135     | 91              |
| Normal B stars  | 21,658  | 15,087          |
| Hot subdwarfs   | 948     | 727             |
| White dwarfs    | 160     | 127             |

Therefore, the normal OB sample contains 15,178 different stars; the full total also includes the other hot objects. The recovery estimate was about
89 +/- 22% for stars earlier than B7 and 57 +/- 16% for B8-B9, because late B spectra are harder to distinguish from early A spectra. These percentages measure
how many existing OB spectra were recovered, rather than the percentage of correct classifications. Within the manual comparison sample, MKCLASS typically
agreed to about one spectral subtype and one luminosity-class level.  
**Drawbacks:** More than 124,000 candidates required visual inspection, making this a slow process that still depends on human judgement. Around 40% of normal OB
spectra could not receive a successful MKCLASS classification, and some outputs were clearly wrong. The reference library does not cover normal stars earlier
than O9. Rotation, emission, chemical-abundance differences and poor data can also weaken agreement with standards. The recovery test contained only 72 OB spectra,
so its uncertainties are large, and it measures completeness only within the observed, quality-selected survey sample. It does not show how many OB stars exist
across the whole Galaxy. Weak helium features make late B stars particularly easy to miss, while differences between high- and low-latitude groups may partly
come from survey selection rather than different stellar origins.

-----------------

## 08-10-2026 T16:15  
**Read arXiv:2110.10669**  
https://arxiv.org/pdf/2110.10669  
older B star classification standards had inconsistent labels and the reference stars that were used were unsuitable and with time the classifcation needed an upgrade. The authors revised the grid and updated the criteria 
for the classification in order to the modern spectra. A standard star is used as a reference star whose spectrum defines the whole classification process. A standard star should be a single star not binary as the combined spectrum
can cause misleading result in other star classification. 

| Spectral line           | Purpose                              |
|-------------------------|--------------------------------------|
| Balmer-line wing widths | Mid/late-B luminosity classification |
| Si III/Si IV ratios     | Early-B temperature classification   |
| Si/He ratios            | Early-B luminosity classification    |
| He I/Mg II ratios       | Later-B temperature classification   |

The authors obtained multiple spectra at R ~ 85,000 from HERMES, removed spectras that would cause problems later on such as the ones obtained from double-lined binaries and Be stars. They tok 157 reference stars. They dropped the resolution to 
~ 4000 and classified using comparison. They also used gaia distances [gaia-distance](./theory.md#gaia-distance-) to help making the grid. They obtained the temperature information using ratios between different silicon lines. Hydrogen lines to
obtain the surface pressure, broader lines mean greater pressure, By obtaining surface gravity they could easily distuingish between luminosity classes. Hence, temperature and surface gravity are considered together.  
**Key-results:** The new grid is more consistent, they authors found out that subtypes such as B6 and B7 were not needed at that resolution and they also demonstarated that stellar rotation influences spectral line measurements. Their big work is that
the grid is now more consistent to the actual physical characteristic of B-type stars especially surface gravity and luminosity which wasn't the case in the old grid system. However, this does not mean that this new grid system can find / calculate any
physical property of the star, it just means it gives consistent measurements of those properties.  
**Drawbacks:**  The revised grid has drastic improvement, but it has some limitations:
1. Balmer wings are less effective when we want to determine the luminosity for hottest B type stars.
2. Stellar winds [stellar-winds](./theory.md#stellar-winds) mess up the spectra of bright supergiant. 
3. some luminosity classes are still difficult to distinguish as the difference gap between them is very small. 
4. Different chemical abundance's also affect the spectral line strength, for hotter B type stars they have more metal lines present. 
5. Constant rotation of the star broadens and blends the spectral lines together.

-----------------------

## 10-10-2026  T16:25
**Read arXiv:astro-ph/9808206**  
https://arxiv.org/pdf/astro-ph/9808206  
Dust makes stars difficult to observe in visible light, while warm dust can add infrared light that makes their absorption lines appear weaker.
The authors investigated whether H-band spectra could still reveal temperature and luminosity class. They built a reference atlas using stars
with known optical MK classifications, then looked for spectral features that change consistently between different types of stars.

| Spectral feature             | Purpose                                             |
|------------------------------|-----------------------------------------------------|
| Hydrogen Brackett absorption | Temperature information, strongest near A types     |
| Neutral metal lines          | Help distinguish cooler spectral types              |
| OH/Mg I EW ratio             | Temperature and gravity information for K3-M5 stars |
| Combined CO/Mg I EW ratio    | Separate late-type dwarf and giant sequences        |

The authors observed 85 approximately solar-abundance stars, covering types O7-M5 and luminosity classes I-V, with the KPNO Mayall 4 m telescope.
Their H-band spectra covered approximately 1.55-1.75 um at R ~ 3000. They avoided stars with unusual chemical abundances or close visual companions.
Only 53 of 78 proposed temperature/luminosity bins contained standards, with much better coverage for cooler stars. They measured nine EW indices:
one hydrogen feature, five neutral-metal features and three molecular features. EW measures absorption strength. For K3-M5 stars, they compared
OH and combined CO absorption with Mg I absorption. Added dust light can weaken both features similarly, so dividing their strengths helps reduce
this effect when the extra light changes little across the wavelengths used. The method uses measured line relations rather than machine learning.  
**Key-results:** Hydrogen absorption is strongest near A types, while metal and molecular features are more useful for cooler stars. At similar temperatures,
molecular absorption is approximately twice as strong in giants as in dwarfs. Using both OH/Mg I and CO/Mg I helps separate temperature and gravity effects.
For K3-M5 stars with S/N > 50, the ratios give a precision of roughly two spectral subclasses, or about 300 K. This precision applies to the cooler-star
calibration. Although the atlas was observed at R ~ 3000, the authors suggested R ~ 1000 could be sufficient for many classification applications.  
**Drawbacks:** Only 85 mostly solar-abundance standards were used, so the same performance is not established for metal-poor or unusual stars.
Many early-type bins are missing, and O/B stars have fewer useful H-band features; the two-subclass precision should not be applied to them.
The ratios help distinguish dwarfs from giants but cannot reliably separate every neighbouring luminosity class. They also assume a smooth extra
continuum; emission, blended lines or strongly changing dust light can affect the results. Atmospheric absorption residuals and OH airglow make
weak features harder to measure, and very faint targets may require R ~ 5000. The quoted precision comes from the empirical calibration and
measurement errors, rather than a large independent test of all dust-obscured stars.

-----------------------


## 12-10-2026  T20:05  
**Read arXiv:2511.02221**    
https://arxiv.org/pdf/2511.02221  
The emission lines of Be stars can vary in strength and form, so that they are hard to find in large surveys. Authors
used deep learning to pick B-type spectra from LAMOST DR11 and integrated them with the existing H-alpha emission catalogues.
A manual search for Be stars.

| Feature / method                            | Purpose                                     |
|---------------------------------------------|---------------------------------------------|
| Blue optical spectrum, 3700-5600 A          | Identify broad stellar spectral classes     |
| Bidirectional LSTM and convolutional layers | Learn patterns from the normalized spectra  |
| H-alpha emission catalogue matches          | Identify possible Be stars                  |
| H-K and K-W1 infrared colours               | Separate classical and Herbig Be candidates |

A total of 30,000 training/test spectra were used, split into 6 classes (B, A, F, G, K, M) and 5000 spectra per class and g-band S/N >= 10. The B sample is matched by LAMOST DR11 and Liu et al. (2019) with a small number of O spectra. They split the sample
Separated into 70% training and 30% test set. The first 1800 flux values (from about 3700-5600 A) were normalized and scaled, and
High flux outlier and short missing sections interpolated. The model was composed of three bidirectional LSTM layers and three convolutional layers.
Two layers and a final classification output. It was used for DR11, MKCLASS and visual identification of B candidates.
Confirmed objects were compared to the catalogues of H-alpha emission and searched for Be features. The extinction-corrected H-K and K-W1 colors.
These were then used to separate the classical and Herbig Be candidates.  
**Key-results:** Test accuracy for 6 classes was 97.86% and precision and recall for B class both 99.33%. These values represent the average values across the broad spectrum.
Classification and not direct Be identification. The model was chosen based on 55667 B candidates, with 20,037 of these being removed due to overlap with other spectra.
40,223 B-type spectra were received of which 20,186 were confirmed, a figure of 34,630 new candidates. The authors claimed 8298 Be stars,
Which comprises 4511 new discovered objects. The sample size of each subset of the new data is listed below.The number of stars in each subset of the new sample is given as follows: classical Be, 3363; Herbig Be, 35; mixed, 870; possible Herbig, 18.
Be and 225 with insufficient infrared data.  
**Drawbacks:** Despite this, weak or variable emission objects might need to be identified manually and using emission catalogues; be identification is still required.
missed. The high test accuracy is not necessarily indicative of a high proportion of survey candidates since only 58.3% of new B candidates were verified.
purity. A separate final untouched test set and separation of repeat observations by unique star are not clearly described, creating,
possible evaluation concerns. The uncertainty is inherited from the previous catalogue, and transfer to other surveys was not
demonstrated. The subclasses of infrared colors are uncertain because they are based on extinction and distance estimates. The paper also includes 4512.Also 4512 are listed in the paper.
one table heading where its infrared categories add up to 4511.

-----------------------

## 15-10-2026  T22:14
**Read arXiv:2305.00305**   
https://arxiv.org/pdf/2305.00305  
The older spectral classes are not always reliable in identifying blue supergiants. The authors wished to use a more consistent method to choose luminescent late O.
and B stars for studies of massive-star evolution. They did not just use catalogue labels for the shape of the Hβ absorption line, but also relied on it.
This is mainly associated with our classification work as it is an example of the usefulness of a simple measurement of the hydrogen line when trying to find luminous stars.

| Feature / data                    | Purpose                                                    |
|-----------------------------------|------------------------------------------------------------|
| HERMES, FIES and FEROS spectra    | Obtain detailed optical spectra of late O and B stars      |
| Hβ line shape                     | Select stars in the desired luminosity-related region      |
| Repeated observations             | Check for stars showing more than one set of binary lines  |
| Gaia and ALS III catalogue        | Estimate distances and assess sample completeness          |

In the first sample there are approximately 11,000 spectra of 1,600 stars. HERMES observations were made with the 1.2 m Mercator telescope, FIES and FEROS
provided additional spectra. The instruments ranged from 25,000 - 85,000 resolving powers. The spectra were normalized and selected by the authors.
The best observation of each star, and repeated observations to study binaries. They fitted Hβ and measured the difference
between its full widths at three-quarter and one-quarter line depth, called FW3414(Hβ). This is the shape of the absorption profile, not the one of the emission profile.
Only its overall power is considered. The selection boundary used was an 7.5 Å. The number of working stars in the sample was 728. The physical explanation is the wings are made of the hydrogen-line material.
are sensitive to the pressure of the atmosphere, and, therefore, their shape is helpful in the discrimination of stars of different surface gravities.

**Key-results:** The study has compiled a large sample of about 500 O9-B9 stars of luminosity classes I-II as well as ~250 late O
Other luminosity classes, particularly and, early B stars. The measurement of Hβ was used to help select for luminous objects, and revealed problems in older classifications.
The size of the sample is approximately 80% of the relevant stars brighter than B magnitude 9, within 2 kpc, of ALS III. This percentage describes
Sample coverage, rather than classification accuracy. The work offers a practical selection method and reference database for future studies of OB stars.

**Drawbacks:** This is because there are still regions of the Southern hemisphere without observations, and this completeness estimate is for a given set of observations.
Brightness and range of vision. Hβ boundary is a physical selection of a region, not a class of OBs or a unique luminosity class.
Previous classifications were used to a certain degree in the first choice of targets, so it was not an entirely independent selection from previous catalogues.
Winds can affect binary spectra and profiles, and need to be inspected. The primary constraint for our use of this diagnostic is that they are only available for a small number of projects.
To LAMOST, it was necessary to check the behaviour at lower resolution and different noise level, which is not done in this paper.
-----------------------

## 16-10-2026  T16:28
**Read arXiv:2410.15242**   
https://arxiv.org/pdf/2410.15242  
Many late B stars were overlooked in the previous LAMOST OB catalogue due to their similar spectrum with early A stars. The authors updated the selection rules
With DR7, trying to recover more of these objects and offer spectral classifications. This paper is a follow-on to the DR5 study previously undertaken.
logged, but with a larger dataset and updated line strength boundaries.

| Spectral feature / method      | Purpose                                                 |
|--------------------------------|---------------------------------------------------------|
| Ca II K compared with Hγ       | Select likely OB candidates                             |
| Mean strength of nine Fe lines | Remove cooler-star contaminants                         |
| He I and He II features        | Confirm B and O spectra during inspection               |
| MKCLASS reference matching     | Assign spectral subtypes and luminosity classes         |
| Balmer emission                | Identify Be stars or candidates                         |

In this work, the authors have studied 5,731,921 LAMOST spectra that have g-band S/N >= 15. They measured the equivalent widths of the absorption,
To adjust the Ca II K/Hγ and Fe/Hγ selection boundaries, they used known OB samples. Stronger Hγ absorption (revised cuts), helped to retain
late B candidates. The number of candidates requiring visual inspection was 165,384 after cuts and inclusion of spectra with incomplete measurements.
Finally, confirmed spectra were compared to MK standards, with the resolution of the LAMOST standard spectra adjusted to match the resolution of MKCLASS spectra, which is around R ~ 1800. For stars observed
Many times, the best-S/N spectrum provided the accepted classification. The Be objects were indicated by an inspection of the Balmer emission.

**Key-results:** There are 37,778 spectra for 27,643 stars, including 3827 new spectra of 228 O stars and 27,415 B stars in the catalogue.
identified. More late B stars were recovered in the revised selection. 18,151 stars were provided single classifications by MKCLASS and 1,972 were
Of those that received types, 7,520 were classified as unclassified—these were assigned to a variety of features with conflicting types. In addition, the authors also found 3,006 Be stars or candidates.
When comparing repeated observations, there was a reduction in the differences of subtypes from about two subclasses at S/N < 35 to one at S/N > 60.
These differences do not prove the correctness of each of the assigned labels, but only repeatability.

**Drawbacks:** The manual inspection of the candidates' confirmations was still very heavy. Low S/N, emission & unusual chemical features can prevent
A consistent MKCLASS result. The different classifications illustrate the difference between the detection of an OB star and its detailed classification.
Late B and early A spectra are still hard to tell apart. The paper provides two conflicting figures of 16,110 and 16,610 for its good quality.
It's important to take caution when it comes to classification subset, because total should be taken with caution. Our evaluation: The larger late-B sample is helpful but should not be considered a truly representative sample.
The labelled data was used without validating the quality flags and ambiguous data.

-----------------------

## 25-10-2026  T16:38
**Read arXiv:2608.30200**  
https://arxiv.org/pdf/2608.30200  
The previous LAMOST OB catalogues failed to provide subtypes for all confirmed objects and were incomplete. This work was expanded by Yang et al., with the use of DR10,
combining Gaia colour and brightness information with spectral-line selection. Their primary aim was to follow up the creation of a larger OB catalogue and its Galactic distribution.
The key difference here, for our work, is between detection and a reliable training label, namely detailed subtype and luminosity class, a successful detection is no guarantee of a reliable training label.

| Spectral feature / method          | Purpose                                                              |
|------------------------------------|----------------------------------------------------------------------|
| Gaia colour and absolute magnitude | Select the region occupied by luminous, hot stars                    |
| Ca II K compared with Hγ           | Select likely hot spectra using absorption strengths                 |
| Mean strength of nine Fe indices   | Reject cooler contaminants with stronger metal absorption            |
| He I, He II and Mg II 4481         | Visually distinguish OB candidates from neighbouring spectral types  |
| Resolution-matched MKCLASS spectra | Assign spectral subtypes and luminosity classes                      |

The authors employed the low resolution spectra (R ~ 1800) obtained by LAMOST. Their primary requirement was a g-band S/N > 15, with some observations also having S/N unavailable.
Cuts were made on the Gaia colour and the absolute magnitude, followed by cuts on Ca II K, Hγ and the mean Fe index. Important: Stars from which Gaia data is not available.
There were no automatic cutoffs for astrometry, so the lack of astrometry did not exclude a possible OB star. The final candidate list needed to be checked visually for 158,748 spectra.
Known objects and stars that had been missed were added, too.

The order is important as each step addresses a different question. Colour and brightness aid in the identification of plausible hot, glowing objects, line indices narrow down the selection of candidates;
The visual inspection determines if the anticipated helium and other elements are present or not. None of these steps alone sets a definite MK subtype.
The width of the observed lines required a more extensive reference library than was originally used for MKCLASS, so that 1.8 Å to 2.8 Å was expanded. If not, instrumental broadening of the lines might be mistaken for differences between stars.
For repeated observations the highest-S/N spectrum was used as the adopted classification.

**Key-results:** The last sample provides spectra for 48,463 stars, of which 6,907 are new identifications. The classification breakdown including Appendix B, is:

| Classification result                             | Stars      |
|---------------------------------------------------|------------|
| Definite subtype and luminosity class             | 24,638     |
| Subtype without luminosity class                  | 101        |
| Different diagnostic lines give conflicting types | 8,950      |
| Unclassifiable                                    | 580        |
| Question-mark labels                              | 281        |

There were 24,638 stars that had both classifications; 22,960 of those stars were given a quality classification of good or better. The reported 99.92% recovery is for a quality selected comparison sample.
It should not be interpreted as accurate subtype labels (99.92%) nor completeness across the Galaxy (99.92%).

**Drawbacks:** There is a significant amount of manual labor still needed in the confirmation process. Many catalogue entries are improperly classified, leaving them unsuitable for use as unquestioned reference labels.
For instance, a type derived from the calcium line may not agree with the type derived from the hydrogen-line or metal-line, and a cast-in of such an object in one type could obscure the lack of agreement.
A desirable next step for our classifier would be to focus on the subset of objects that were well classified, review the distribution of subtypes, and create a separate set of objects that were ambiguous for classification.
This is what we will use the catalogue for and not a validation done by the authors. A larger catalogue supplementing survey coverage, quality cuts and previous catalogues, also adds to a larger catalogue.
Not to be assumed that should be an unbiased sample of all B stars. Stars recovered by the survey but not observed in the recovered data cannot be recovered in the observed data.

-----------------------



## 26-10-2026  T18:40
**Read arXiv:2110.06246**  
https://arxiv.org/pdf/2110.06246  
authors examined whether it is possible to derive the early-type stellar parameter with a consistent way from LAMOST spectra by machine learning.
They employed SLAM (Stellar Label Machine) and synthetic TLUSTY spectra. The outputs are: effective temperature, surface gravity, metallicity, and projected rotational velocity,
Instead of MK subtype labels. This makes the paper more useful for our classification work, since even the stars bearing the same label may exhibit different physical properties which affect their lines.

| Feature / method                       | Purpose                                                            |
|----------------------------------------|--------------------------------------------------------------------|
| Non-LTE TLUSTY model spectra           | Supply spectra with specified physical parameters                  |
| SLAM support vector regression         | Learn the relation between parameters and spectral flux            |
| Balmer and He I features               | Help constrain temperature and surface gravity                     |
| Rotational broadening                  | Represent projected rotational velocity, v sin i                   |
| Synthetic tests and observed standards | Compare internal performance with performance on real spectra      |  

SLAM learns a forward model: it's a prediction of the spectrum that a set of stellar parameters should produce. Parameters for an observed spectrum can be estimated by finding
Values that maintain its flux pattern. In this approach, measurements are combined together and are effective when measurements are influenced by overlapping features such as temperature, gravity, and rotation.
But as long as the training spectra represent the behavior of a flexible algorithm can only learn that behavior.

The observed spectra have been normalised and the radial velocities corrected prior to fitting. The low-resolution survey was done with synthetic spectra that were broadened and adapted for R ~ 1800.
The survey was conducted in medium resolution with R ~ 7500. The training sets adopted were 1000 and 5000 spectra. The temperature grid start at 15,000 K for B stars.
Therefore, its use with cooler late-B stars is beyond the scope of training. This is not extrapolating a value that exists between values that are already represented in the grid.
Validation comprised synthetic tests and observations of 28 stars observed at high resolution and degraded to the survey resolutions. This second check is particularly useful: synthetic tests ask if
Parameters for the method can be extracted from its model family, and observed standards show the differences between models and actual stellar spectra.

**Key-results:** The training boundaries are brackets for 3,931 low resolution targets and 578 medium resolution targets.The training boundaries are brackets for 3,931 low resolution targets and 578
medium resolution targets. The reported scatter against published high-resolution estimates was:

| Parameter                    | Low resolution | Medium resolution |
|------------------------------|----------------|-------------------|
| Effective temperature        | 1,642 K        | 2,185 K           |
| Surface gravity, log g       | 0.25 dex       | 0.29 dex          |
| Projected rotation, v sin i  | 42 km/s        | 11 km/s           |

Low resolution spectra are better to constrain temperature and gravity due to the wider wavelength coverage, whereas medium resolution are better to constrain rotation.
An important design consideration for our work is that if we increase the resolution, it does not necessarily mean increasing the estimates, if we lose some wavelengths in the process.  

**Drawbacks:** The majority of catalogue predictions are extrapolations and provided as provisional estimates. The lower temperature limit is therefore a limiting factor for our late-B work,
It's no small matter. This is one of the reasons why a model-only validation is not enough, since smaller errors were achieved with synthetic tests.
Finally, the external comparison has only 28 stars, which is not enough to serve as a benchmark method and cannot be used for automation. 
These parameters may help answer the questions of why there are disagreements between subtype labels for our project, but would not be definitive labels since they would bring their model assumptions and errors to a classifier.
If a comparison of subtypes were to be attempted, the parameter uncertainties would have to be preserved and the predictions within the training grid would have to be separated from the predictions that lie beyond the grid.  
[Model findings](./theory.md#paper-findings-1)

-----------------------


## 28-10-2026  T20:38
**Read arXiv:1409.4668**  
https://arxiv.org/pdf/1409.4668  
The authors have analysed H-band emission features in Be stars from SDSS-III/APOGEE. Circumstellar gas disks, which add to the spectral lines in be stars.
Thus, the Brackett profile may contain information regarding both the photosphere and the disk. This is directly applicable to our reading for Br11/Br13:
It can be misleading to use a relation based on a normal absorption spectrum if the emission modifies the line strength or shape observed.

| Spectral feature / method             | Purpose                                                                |
|---------------------------------------|------------------------------------------------------------------------|
| Br11 and other Brackett profiles      | Identify emission and shell absorption                                 |
| Separation of violet and red peaks    | Investigate the velocities of line-emitting disk material              |
| Violet/red peak intensity ratio, V/R  | Describe asymmetry between the two emission peaks                      |
| Fe II and C I emission                | Compare line formation in different disk regions                       |
| Repeated observations                 | Examine changes that a single observation may miss                     |

The sample size is 238 stars observed 1082 times, primarily at R ~ 22500. Of these, 202 were found through visual inspection and 36 were deliberately targeted.
The authors normalised the spectra and measured the resolved emission peaks (typically with S/N > 50). Contaminated measurements were not used.
They were not tasked to produce an automatic classifier for normal B-star subtypes, but instead were asked to detect and classify the emission features.

The peak separation is the difference in velocity between the approaching and receding material producing the emission. If the interpretation adopted is the rotating-disk interpretation,
The greater separation tends to indicate that the material is moving at a greater speed closer to the star. The V/R ratio is a different question: It compares peak heights,
so it does not measure the total strength of the emission, but rather asymmetry. The two profiles shown above can have different information regarding disk structure because their total strength is the same.
If features are selected later to be a part of a classifier, these distinctions will be important, because EW is not an interchangeable measurement with peak separation and peak ratio.

**Key-results:** 128 stars were newly reported for emission. Weaker Brackett lines tended to have larger peak separations, as they tend to form at a closer distance to the star,
Fe II emission mapped the more distant areas. The mean Br11-line-emitting radius estimate was 2.21 +/- 0.73 stellar radii for 19 non-shell stars having approximately symmetric peaks.
The result is for a selected subset of the data, and a model-based line-formation radius, not a direct measurement of the radius for each disk in the catalogue.

The primary implication for our classification work is that different infrared lines may have different responses to the same disk. A shift in the Br11/Br13 measurement.
Need not be a change in the temperature of the stars. We should first determine whether the profile has emission, shell absorption or asymmetry before trying to use it as an indicator of a subtype.
This is our calibration of the paper based on the results it provided, but not a subtype calibration as established by this study.

**Drawbacks:** These spectra are not classified in the approach developed by the authors, as He I 17007 Å is not included in the APOGEE spectral range.
The emission measurements are complicated by the Br12/Br14 continuum placement, and by airglow and underlying photospheric absorption which were not removed prior to peak separations.
Estimates of disk-radius are based on the rotating-disk assumptions and are less reliable for asymmetric or shell profiles. Visual selection, targeted and variable emission.
Also, it prevents the sample from being considered as a representative sample of all B stars. In our application, paper is used to flagging Be like profile and evaluating it separately,
However, it is not a general automatic separation criterion for all Be stars to separate from normal B stars.

-----------------------

## 5-11-2026 T18:46
**Read Gray & Corbally (2014, AJ 147, 80)** S 
https://www.appstate.edu/~grayro/mkclass/mkclass.pdf  
The authors developed MKCLASS to automate classification by comparing stellar spectra directly with MK standards. It estimates a rough type and then refines the subtype and luminosity class, checking for spectral peculiarities.

| Feature / method                 | Purpose                                       |
|----------------------------------|-----------------------------------------------|
| MK standard spectra              | Define the reference classification grid      |
| Line ratios and spectral indices | Compare temperature and luminosity indicators |
| Iterative comparison             | Refine the initial spectral type              |

**Key-results:** The accuracy is estimated to be approximately 0.6 spectral subclass and 0.5 luminosity class by comparing it with human classifications.
Not an accuracy guarantee for any particular OB, these are general results over the tested spectrum.
The program classifies the subtype and luminosity class and is able to identify a few spectral peculiarities, and provides more information than just an O/B/A classification.
In our project it could be used to give “temporary” labels optically and to give another classifier a method for comparison.
Consistency between methods would be given by the agreement with MKCLASS but would not be a proof of the validity of either classification.

**Drawbacks:** The published version is very basic and only has O-star support based on criteria in 3800 - 5600 Å, and does not directly classify APOGEE H-band spectra.
The observed spectra should be resolved in the same way as the standards.
The overall accuracy reported should not be assumed for our SDSS sample without verification.
The inability to confidently establish reliable O-star subtypes, particularly with limited support for O stars, is another issue that hinders the use of B stars.
The output of we would have to inspect the diagnostic lines and compare a subset of them with independently reviewed classifications before using the output as reference labels.
-----------------------

## 5-11-2026 T15:46
**Read arXiv:astro-ph/0506705**   
https://arxiv.org/pdf/astro-ph/0506705  
The authors obtained H- and K-band spectra of 37 optically visible O3–B3 stars, covering most luminosity classes at R ~ 8000–12000.
The atlas supports comparison with optical classifications and testing of stellar-atmosphere models.

| Feature / method                       | Purpose                                             |
|----------------------------------------|-----------------------------------------------------|
| H- and K-band spectral profiles        | Compare OB temperature, luminosity and wind effects |
| Atmospheric models                     | Interpret the observed line profiles                |
| Brackett spectra of six early-A dwarfs | Help remove absorption in telluric standards        |

**Key-results:** The atlas will relate the observed infrared spectra with the temperature, luminosity and wind characteristics of OB stars.
For comparison with models of the atmosphere. The quality required varies according to the job, as detailed profile analysis will need R > 5000 and S/N > 150.
With a broader spectral classification, R ~ 1000–2000, but with S/N ~ 100, it is still acceptable. In our work this distinction helps us to determine the amount of information that is reasonable to be extracted.
from a spectrum. The six early-A dwarfs, whose accompanying spectra also help to eliminate hydrogen absorption, also minimize the possibility that correction residuals are caused by a lack of hydrogen absorption in telluric standards.
confused with the characteristics of the desired star.

**Drawbacks:** Although the atlas is very helpful for comparing infrared spectra, the 37 selected stars are far from a complete coverage of the subtypes and luminosity classes, and the authors did
Not suggest them as official NR classification criteria. It doesn't cover late-B stars, and doesn't offer a full training, as the sequence ends at B3.
Our B-star classification work is set. Comparing its survey data with other spectra would, of course, have to be done with caution as the faint or noisy spectra might not satisfy the stated quality specifications.
For APOGEE spectra, this restriction is complicated by their narrower H-band window, in which some of the diagnostics that are available over the bulk of the atlas were not available.

-----------------------


## 12-11-2026 T19:21
**Read arXiv:2109.09775**   
https://arxiv.org/pdf/2109.09775  
Guo et al. used medium-resolution LAMOST spectra (R ~ 7500) to identify early-type stars and look for radial-velocity changes across visits.
The paper is relevant to our work because it shows how far a few optical line measurements can take us when grouping B stars, and how repeat spectra can flag some stars for closer inspection.

| Feature / method                 | Purpose                                                |
|----------------------------------|--------------------------------------------------------|
| Hα and He I equivalent widths    | Group early-type stars by their optical line strengths |
| Mg b index                       | Help screen out cooler stars                           |
| Repeat radial-velocity measures  | Identify candidate spectroscopic binaries              |
| Monte Carlo simulations          | Estimate the fraction missed by the observing cadence  |

The authors used stars with published classifications to set boundaries in the Hα versus He I equivalent-width diagram.
The groups were roughly O–B4, B5, B7, and B8–A4. The last group spans the B/A boundary, so its label alone would leave a late-B candidate's subtype unresolved.
For repeat visits they measured velocities relative to each star's highest-S/N spectrum and required a statistically significant difference exceeding 15.57 km/s.

**Key-results:** The final catalogue contains 9,382 early-type candidates with S/N > 40. The binary analysis used 2,911 stars with repeat observations.
After correcting for missed detections, the authors estimated binary fractions of 68%, 52%, 44%, and 44% across the four groups from hottest to coolest.
For our classifier, repeat-visit velocity changes could flag spectra whose line profiles or apparent subtype need to be checked for a companion's contribution.

**Drawbacks:** The equivalent-width groups are too broad to serve as individual MK subtype labels. The sample excludes emission profiles, and the cuts were developed on higher-S/N, medium-resolution data.
Sparse visits can miss binaries with small velocity shifts or poorly sampled orbits. The corrected fractions depend on the simulated period and mass-ratio distributions.

-----------------------


## 13-11-2026 T10:58
**Read arXiv:astro-ph/9702237**   
https://arxiv.org/pdf/astro-ph/9702237  
Blum et al. used near-infrared H-band spectra (R ~ 570) of nine stars with optical classifications to test whether hydrogen and helium absorption could recover their OB subtypes.
The method uses spectra from 1.5 to 1.8 μm and was designed for stars obscured by dust at optical wavelengths.

| Feature / method             | Purpose                                               |
|------------------------------|-------------------------------------------------------|
| He I at 1.7002 μm            | Track absorption strongest near late O and early B    |
| Hydrogen Brackett absorption | Help distinguish early O from later B types           |
| Brackett line widths         | Compare B dwarfs and supergiants                      |
| Gaussian line fits           | Measure absorption equivalent widths                  |

The authors normalized each spectrum with a low-order continuum fit and plotted the He I equivalent width against optical subtype.
He I weakened on both sides of its peak, while Brackett absorption was weak or absent in the earliest O stars and stronger in later B stars.
That matters because a weak He I line alone can fit either end of the sequence, so the Brackett lines help tell them apart.

**Key-results:** Combining the two diagnostics suggested a precision of roughly two subtypes over O4–B7 in the initial sample.
The B supergiants had narrower Brackett profiles than the B dwarfs, and their absorption remained visible to higher series members.
For Br11–Br15, the two B dwarfs had line widths (FWHM) of about 60 Å, while the widest of these lines in the B supergiants was 44 Å.
Br19 was visible in the supergiants, while the dwarf spectra reached Br15 or Br16.
For our APOGEE work, this supports checking Brackett line strengths alongside line widths and accounting for luminosity class when comparing subtypes.

**Drawbacks:** The nine-star sample gives only a preliminary precision estimate and sparse coverage of subtype and luminosity class.
At this resolution, He II detections were tentative because of nearby Brackett absorption and telluric features.
The He I 1.7002 μm line is outside APOGEE's wavelength coverage, so applying the approach there would require a different helium diagnostic.

-----------------------
