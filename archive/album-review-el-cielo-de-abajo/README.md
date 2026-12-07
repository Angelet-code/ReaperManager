# Revisión de «El cielo de abajo» (nov 2026)

Scripts de una sesión de revisión, pieza a pieza (`p02`…`p10`), sobre un proyecto que vive fuera de este repo
(`piece.py` apunta a su `.rpp`). Se guardan como historial, no como herramientas: cada `pNN_fix*.py` corrige una
pieza concreta y varios importan al anterior.

Lo reutilizable es `piece.py` (lee el MIDI de la toma activa de un `.rpp` entre compases), `ed.py` y `view.py`.
Si vuelven a hacer falta, pásalos a `scripts/` con la ruta del `.rpp` como argumento en vez de fija.
