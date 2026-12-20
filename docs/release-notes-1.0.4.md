# FH2 Car Converter 1.0.4

A fix for the converter page not opening.

## Fixed

- **"PermissionError: [WinError 10013]" when starting the converter.** The page always opened on port 8766. Windows
  sometimes reserves a range of ports for itself (Hyper-V and WSL do, and the range can move each time Windows
  starts), and when 8766 fell inside it the page stopped with a traceback. It now tries 8766 first. If that port
  is reserved, or already in use because the page is open in another window, it takes a free port instead, says
  so in its window and opens your browser at that address.

## Updating

Download **Source code (zip)** below and unpack it over your old folder, or into a new one. Your `converter.ini`
and work folder aren't in the zip, so your settings and builds stay as they are.
