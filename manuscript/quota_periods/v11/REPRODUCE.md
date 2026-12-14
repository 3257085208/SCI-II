# Reproduction (v1.1)

## Requirements
Python 3.10+, NumPy, SciPy, pandas, Matplotlib, Liberation Sans, TeX Live (or Tectonic).

## Rebuild the manuscript

    python refresh.py && python batch.py && python batch.py --rep
    python deadlines.py && python progress.py && python verify.py && python profile.py
    python archival.py && python paired.py && python matching.py && python sensitivity.py
    python phase/design.py && python references.py && python raw9.py && python timing.py
    python robustness.py && python check.py && python r10.py
    pdflatex paper.tex && pdflatex paper.tex
    pdflatex supplement.tex && pdflatex supplement.tex

`r10.py` reads the Round 10 result archives (see `DATA_INDEX.md`) and regenerates `data/r10_*.csv` and `figures/Page008.*`.

## Verify the archives

    cd ../round9/results/LEC-069 && sha256sum -c SHA256SUMS.txt
    cd ../round10/results/LEC-069 && sha256sum -c SHA256SUMS.txt

## Notes

- Past rounds' archives are not duplicated inside the paper package; they are referenced by path and hash.
- Figure PDFs and SVGs may carry different metadata after a rebuild; `SHA256SUMS.txt` covers the committed versions.
