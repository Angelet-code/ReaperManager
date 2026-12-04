# generator

Pieza creada con `scripts/new-piece.mjs` (plantilla **orquesta**) sobre el motor de Reaper Manager
(`docs/music-engine.md`).

- `piece.mjs`: tempo, secciones, balance y opciones de interpretación. `node piece.mjs` escribe `out/`.
- `tracks.mjs`: cada pista declara su perfil (librería + patch). Cambiar de librería = cambiar el perfil.
- `parts/`: notas y curvas dinámicas por sección. El motor decide cómo se tocan.

Cargar en REAPER (pestaña nueva, con el bridge activo):

```powershell
node .\bin\reaper-manager.js send "A:/PROYECTOS/OPENCODE/Reaper Manager/pieces/el-jardin-del-viento/generator/out/build.json"
```

Después, para iterar, reenviar solo las pistas cambiadas: `out/cmd/<PISTA>.json` (replace_midi).
