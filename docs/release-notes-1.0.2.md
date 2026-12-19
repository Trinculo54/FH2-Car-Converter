# FH2 Car Converter 1.0.2

A fix for first-time setup.

## Fixed

- **"No module named 'numpy'" when starting the converter.** The converter needs three Python libraries, numpy,
  Pillow and scipy, and a Python without them stopped with a traceback. **Convert FH6 Cars.cmd** now checks before
  it opens the page:
  - if a library is missing, it asks whether to install them and does it with pip;
  - if Python isn't found, or is older than 3.11, it says so and where to get it.
- **scipy was missing from the guides.** The setup guide and the converter guide named only numpy and Pillow. They
  now name all three, and the libraries are listed in `requirements.txt`, so
  `python -m pip install -r requirements.txt` installs them. The page's Settings check looks for scipy too.

## Updating

Download **Source code (zip)** below and unpack it over your old folder, or into a new one. Your `converter.ini`
and work folder aren't in the zip, so your settings and builds stay as they are.
