# FreightDesk

Internal API used by the shipping desk. Runs as a Windows service on `SHIP01`, port 5080.

- `GET /health`
- `GET /carriers`
- `GET /rates/{kg}` price of a parcel, formatted for the German price list
- `GET /cutoff?utc=2026-07-01T10:00:00Z` whether the parcel still leaves today (16:00 local time)
- `POST /labels/{id}/print` prints a label on the Zebra printer at the desk

The carrier token is stored encrypted in `C:\ProgramData\FreightDesk\token.bin`. Without it the service doesn't start.
